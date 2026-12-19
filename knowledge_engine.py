
from collections import deque
from datetime import datetime, timedelta

from sqlalchemy import and_, or_

from models import (
    db,
    Resource,
    Topic,
    TopicConnection,
    TopicDependency
)


def calculate_connection_strength(topic_a, topic_b):
    """Calculate connection strength using shared resources and tags."""

    resources_a = {resource.id for resource in topic_a.resources}
    resources_b = {resource.id for resource in topic_b.resources}

    shared_resources = resources_a.intersection(resources_b)

    tags_a = {
        tag.name.lower()
        for resource in topic_a.resources
        for tag in resource.tags
    }

    tags_b = {
        tag.name.lower()
        for resource in topic_b.resources
        for tag in resource.tags
    }

    shared_tags = tags_a.intersection(tags_b)

    resource_score = min(len(shared_resources) * 25, 60)
    tag_score = min(len(shared_tags) * 10, 30)

    manual_connection = TopicConnection.query.filter(
        or_(
            and_(
                TopicConnection.source_id == topic_a.id,
                TopicConnection.target_id == topic_b.id
            ),
            and_(
                TopicConnection.source_id == topic_b.id,
                TopicConnection.target_id == topic_a.id
            )
        )
    ).first()

    manual_score = 10 if manual_connection else 0

    return min(resource_score + tag_score + manual_score, 100)


def get_topic_connections():
    topics = Topic.query.order_by(Topic.name).all()
    connections = []

    for index, topic_a in enumerate(topics):
        for topic_b in topics[index + 1:]:
            strength = calculate_connection_strength(topic_a, topic_b)

            if strength > 0:
                connections.append({
                    "source": topic_a.id,
                    "target": topic_b.id,
                    "source_name": topic_a.name,
                    "target_name": topic_b.name,
                    "strength": strength,
                    "label": (
                        "Strong" if strength >= 60
                        else "Moderate" if strength >= 30
                        else "Weak"
                    )
                })

    return connections


def get_knowledge_gaps():
    """Identify empty, isolated and unsupported prerequisite topics."""

    topics = Topic.query.order_by(Topic.name).all()
    connections = get_topic_connections()

    gaps = []
    connected_ids = set()

    for connection in connections:
        connected_ids.add(connection["source"])
        connected_ids.add(connection["target"])

    for topic in topics:
        if not topic.resources:
            gaps.append({
                "topic": topic.name,
                "reason": "No learning resources have been saved for this topic.",
                "type": "Empty topic"
            })

        elif len(topics) > 1 and topic.id not in connected_ids:
            gaps.append({
                "topic": topic.name,
                "reason": "This topic has no detected connections with other topics.",
                "type": "Isolated topic"
            })

    for dependency in TopicDependency.query.all():
        prerequisite = dependency.prerequisite
        dependent = dependency.dependent

        if prerequisite and dependent and not prerequisite.resources:
            gaps.append({
                "topic": prerequisite.name,
                "reason": (
                    f"This is a prerequisite for {dependent.name}, "
                    "but has no learning resources."
                ),
                "type": "Missing prerequisite resources"
            })

    return gaps


def find_concept_bridges(start_id, end_id):
    """Find the shortest connection path using breadth-first search."""

    if start_id == end_id:
        return []

    topics = {
        topic.id: topic
        for topic in Topic.query.all()
    }

    if start_id not in topics or end_id not in topics:
        return []

    adjacency = {topic_id: set() for topic_id in topics}

    for connection in get_topic_connections():
        source = connection["source"]
        target = connection["target"]

        adjacency[source].add(target)
        adjacency[target].add(source)

    for dependency in TopicDependency.query.all():
        source = dependency.prerequisite_id
        target = dependency.dependent_id

        if source in adjacency and target in adjacency:
            adjacency[source].add(target)
            adjacency[target].add(source)

    queue = deque([[start_id]])
    visited = {start_id}

    while queue:
        path = queue.popleft()
        current = path[-1]

        if current == end_id:
            return [
                {
                    "id": topic_id,
                    "name": topics[topic_id].name
                }
                for topic_id in path
            ]

        for neighbour in sorted(adjacency[current]):
            if neighbour not in visited:
                visited.add(neighbour)
                queue.append(path + [neighbour])

    return []


def get_dependency_map():
    dependencies = TopicDependency.query.all()

    return [
        {
            "id": item.id,
            "prerequisite_id": item.prerequisite_id,
            "prerequisite": item.prerequisite.name,
            "dependent_id": item.dependent_id,
            "dependent": item.dependent.name
        }
        for item in dependencies
        if item.prerequisite and item.dependent
    ]


def check_learning_prerequisites(topic_id):
    """Check whether all prerequisite topics have completed resources."""

    dependencies = TopicDependency.query.filter_by(
        dependent_id=topic_id
    ).all()

    results = []

    for dependency in dependencies:
        prerequisite = dependency.prerequisite

        completed = bool(prerequisite.resources) and all(
            resource.status == "Completed"
            for resource in prerequisite.resources
        )

        results.append({
            "topic": prerequisite.name,
            "completed": completed
        })

    return {
        "allowed": all(item["completed"] for item in results),
        "prerequisites": results
    }


def get_forgotten_resources(days=30):
    """Find completed resources not reviewed within the given period."""

    cutoff = datetime.utcnow() - timedelta(days=days)

    resources = Resource.query.filter_by(
        status="Completed"
    ).all()

    forgotten = []

    for resource in resources:
        last_reviewed = resource.last_reviewed or resource.created_at

        if last_reviewed and last_reviewed < cutoff:
            forgotten.append({
                "resource": resource,
                "days_since_review": (
                    datetime.utcnow() - last_reviewed
                ).days
            })

    return sorted(
        forgotten,
        key=lambda item: item["days_since_review"],
        reverse=True
    )


def get_next_learning_recommendations():
    """Generate explainable next-learning recommendations."""

    recommendations = []
    topics = Topic.query.order_by(Topic.name).all()

    for topic in topics:
        prerequisite_check = check_learning_prerequisites(topic.id)

        if not prerequisite_check["allowed"]:
            continue

        for resource in topic.resources:
            if resource.status == "Completed":
                continue

            score = 0
            reasons = []

            if resource.status == "Learning":
                score += 30
                reasons.append("Already started")

            if len(topic.resources) <= 2:
                score += 15
                reasons.append("Builds topic coverage")

            connection_strength = max(
                (
                    calculate_connection_strength(topic, other)
                    for other in topics
                    if other.id != topic.id
                ),
                default=0
            )

            if connection_strength >= 30:
                score += 15
                reasons.append("Connected to related topics")

            if not resource.last_reviewed:
                score += 10
                reasons.append("Not reviewed yet")

            recommendations.append({
                "resource": resource,
                "topic": topic.name,
                "score": score,
                "reasons": reasons
            })

    return sorted(
        recommendations,
        key=lambda item: item["score"],
        reverse=True
    )


def get_topic_statistics():
    """Calculate learning progress for each topic."""

    statistics = []

    for topic in Topic.query.order_by(Topic.name).all():
        total = len(topic.resources)

        completed = sum(
            1
            for resource in topic.resources
            if resource.status == "Completed"
        )

        progress = round(completed / total * 100) if total else 0

        statistics.append({
            "id": topic.id,
            "name": topic.name,
            "total": total,
            "completed": completed,
            "progress": progress
        })

    return statistics


def record_revision(resource):
    """Save a revision record and update the last-reviewed date."""

    resource.last_reviewed = datetime.utcnow()

    from models import RevisionHistory

    db.session.add(
        RevisionHistory(resource_id=resource.id)
    )

    db.session.commit()
