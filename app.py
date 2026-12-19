
import os
from datetime import datetime

from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, jsonify
)
from sqlalchemy import or_, and_

from models import (
    db, Resource, Topic, Tag,
    TopicConnection, TopicDependency, RevisionHistory
)

from knowledge_engine import (
    get_topic_connections,
    get_knowledge_gaps,
    find_concept_bridges,
    get_dependency_map,
    check_learning_prerequisites,
    get_forgotten_resources,
    get_next_learning_recommendations,
    get_topic_statistics,
    record_revision
)


app = Flask(__name__)
app.config["SECRET_KEY"] = "knowspace-development-secret-key"

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

DATABASE_DIR = os.path.join(BASE_DIR, "database")
os.makedirs(DATABASE_DIR, exist_ok=True)

app.config["SQLALCHEMY_DATABASE_URI"] = (
    "sqlite:///" + os.path.join(DATABASE_DIR, "knowspace.db")
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)


def get_or_create_tag(name):
    name = name.strip().lower()

    if not name:
        return None

    tag = Tag.query.filter(
        db.func.lower(Tag.name) == name
    ).first()

    if not tag:
        tag = Tag(name=name)
        db.session.add(tag)

    return tag


# ---------------- DASHBOARD ----------------

@app.route("/")
def dashboard():
    resources = Resource.query.all()
    topics = Topic.query.all()

    total = len(resources)
    completed = sum(1 for r in resources if r.status == "Completed")
    learning = sum(1 for r in resources if r.status == "Learning")
    pending = sum(1 for r in resources if r.status == "To Learn")

    recommendations = get_next_learning_recommendations()[:5]
    forgotten = get_forgotten_resources()[:5]

    recent = Resource.query.order_by(
        Resource.created_at.desc()
    ).limit(5).all()

    return render_template(
        "dashboard.html",
        total=total,
        completed=completed,
        learning=learning,
        pending=pending,
        topic_count=len(topics),
        recent=recent,
        recommendations=recommendations,
        forgotten=forgotten
    )


# ---------------- RESOURCE LIBRARY ----------------

@app.route("/library")
def library():
    search = request.args.get("search", "").strip()
    topic_id = request.args.get("topic", type=int)
    resource_type = request.args.get("type", "")
    status = request.args.get("status", "")
    sort = request.args.get("sort", "newest")
    favourite = request.args.get("favourite", "")

    query = Resource.query

    if search:
        query = query.filter(
            or_(
                Resource.title.ilike(f"%{search}%"),
                Resource.description.ilike(f"%{search}%")
            )
        )

    if topic_id:
        query = query.join(Resource.topics).filter(
            Topic.id == topic_id
        )

    if resource_type:
        query = query.filter(
            Resource.resource_type == resource_type
        )

    if status:
        query = query.filter(Resource.status == status)

    if favourite == "yes":
        query = query.filter(Resource.is_favourite.is_(True))

    if sort == "oldest":
        query = query.order_by(Resource.created_at.asc())
    elif sort == "alphabetical":
        query = query.order_by(Resource.title.asc())
    else:
        query = query.order_by(Resource.created_at.desc())

    resources = query.all()

    return render_template(
        "library.html",
        resources=resources,
        topics=Topic.query.order_by(Topic.name).all(),
        search=search,
        selected_topic=topic_id,
        selected_type=resource_type,
        selected_status=status,
        selected_sort=sort,
        favourite=favourite
    )


# ---------------- ADD AND EDIT RESOURCE ----------------

@app.route(
    "/resource/add",
    methods=["GET", "POST"],
    endpoint="add_resource"
)
@app.route(
    "/resource/<int:resource_id>/edit",
    methods=["GET", "POST"],
    endpoint="edit_resource"
)
def resource_form(resource_id=None):
    resource = (
        db.session.get(Resource, resource_id)
        if resource_id else None
    )

    if resource_id and not resource:
        flash("Resource not found.", "error")
        return redirect(url_for("library"))

    if request.method == "POST":
        title = request.form.get("title", "").strip()

        if not title:
            flash("Resource title is required.", "error")
            return redirect(request.url)

        if not resource:
            resource = Resource()
            db.session.add(resource)

        resource.title = title
        resource.url = request.form.get("url", "").strip()
        resource.description = request.form.get(
            "description", ""
        ).strip()

        resource.resource_type = request.form.get(
            "resource_type", "Article"
        )

        resource.status = request.form.get(
            "status", "To Learn"
        )

        resource.topics = []
        resource.tags = []

        selected_topics = request.form.getlist("topics")

        for topic_id in selected_topics:
            topic = db.session.get(Topic, int(topic_id))

            if topic:
                resource.topics.append(topic)

        tag_names = request.form.get("tags", "").split(",")

        for tag_name in tag_names:
            tag = get_or_create_tag(tag_name)

            if tag and tag not in resource.tags:
                resource.tags.append(tag)

        db.session.commit()

        flash("Resource saved successfully.", "success")
        return redirect(url_for("library"))

    return render_template(
        "resource_form.html",
        resource=resource,
        topics=Topic.query.order_by(Topic.name).all()
    )


# ---------------- DELETE RESOURCE ----------------

@app.route(
    "/resource/<int:resource_id>/delete",
    methods=["POST"]
)
def delete_resource(resource_id):
    resource = db.session.get(Resource, resource_id)

    if resource:
        db.session.delete(resource)
        db.session.commit()
        flash("Resource deleted.", "success")

    return redirect(url_for("library"))


# ---------------- FAVOURITES ----------------

@app.route(
    "/resource/<int:resource_id>/favourite",
    methods=["POST"]
)
def toggle_favourite(resource_id):
    resource = db.session.get(Resource, resource_id)

    if resource:
        resource.is_favourite = not resource.is_favourite
        db.session.commit()

    return redirect(request.referrer or url_for("library"))


# ---------------- LEARNING STATUS ----------------

@app.route(
    "/resource/<int:resource_id>/status",
    methods=["POST"],
    endpoint="update_resource_status"
)
def update_status(resource_id):
    resource = db.session.get(Resource, resource_id)

    if resource:
        new_status = request.form.get("status")

        if new_status in ["To Learn", "Learning", "Completed"]:
            resource.status = new_status

            if new_status == "Completed":
                resource.last_reviewed = datetime.utcnow()

            db.session.commit()
            flash("Learning status updated.", "success")

    return redirect(request.referrer or url_for("library"))


# ---------------- REVISION ----------------

@app.route(
    "/resource/<int:resource_id>/review",
    methods=["POST"]
)
def review_resource(resource_id):
    resource = db.session.get(Resource, resource_id)

    if resource:
        record_revision(resource)
        flash("Revision recorded successfully.", "success")

    return redirect(url_for("revision"))


@app.route("/revision")
def revision():
    forgotten = get_forgotten_resources(days=30)

    history = RevisionHistory.query.order_by(
        RevisionHistory.reviewed_at.desc()
    ).limit(30).all()

    completed_count = Resource.query.filter_by(
        status="Completed"
    ).count()

    return render_template(
        "revision.html",
        forgotten=forgotten,
        history=history,
        completed_count=completed_count
    )


# ---------------- TOPICS ----------------

@app.route("/topics", methods=["GET", "POST"])
def topics():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get(
            "description", ""
        ).strip()

        if name:
            existing = Topic.query.filter(
                db.func.lower(Topic.name) == name.lower()
            ).first()

            if existing:
                flash("Topic already exists.", "error")
            else:
                db.session.add(
                    Topic(name=name, description=description)
                )
                db.session.commit()

                flash("Topic created successfully.", "success")

        return redirect(url_for("topics"))

    topic_list = Topic.query.order_by(Topic.name).all()

    return render_template(
        "topics.html",
        topics=topic_list,
        topic_objects=topic_list
    )


@app.route(
    "/topic/<int:topic_id>/delete",
    methods=["POST"]
)
def delete_topic(topic_id):
    topic = db.session.get(Topic, topic_id)

    if topic:
        db.session.delete(topic)
        db.session.commit()
        flash("Topic deleted.", "success")

    return redirect(url_for("topics"))


# ---------------- TOPIC CONNECTIONS ----------------

@app.route("/connections", methods=["POST"])
def add_connection():
    source_id = request.form.get("source_id", type=int)
    target_id = request.form.get("target_id", type=int)

    relationship = request.form.get(
        "relationship_type", "Related"
    )

    source = db.session.get(Topic, source_id)
    target = db.session.get(Topic, target_id)

    if not source or not target or source_id == target_id:
        flash("Choose two different valid topics.", "error")
        return redirect(url_for("knowledge_map"))

    existing = TopicConnection.query.filter(
        or_(
            and_(
                TopicConnection.source_id == source_id,
                TopicConnection.target_id == target_id
            ),
            and_(
                TopicConnection.source_id == target_id,
                TopicConnection.target_id == source_id
            )
        )
    ).first()

    if not existing:
        db.session.add(
            TopicConnection(
                source_id=source_id,
                target_id=target_id,
                relationship_type=relationship
            )
        )

        db.session.commit()
        flash("Topic connection added.", "success")
    else:
        flash("These topics are already connected.", "error")

    return redirect(url_for("knowledge_map"))


@app.route(
    "/connections/<int:connection_id>/delete",
    methods=["POST"]
)
def delete_connection(connection_id):
    connection = db.session.get(
        TopicConnection, connection_id
    )

    if connection:
        db.session.delete(connection)
        db.session.commit()

    return redirect(url_for("knowledge_map"))


# ---------------- KNOWLEDGE MAP ----------------

@app.route("/knowledge-map")
def knowledge_map():
    return render_template(
        "knowledge_map.html",
        topics=Topic.query.order_by(Topic.name).all(),
        connections=get_topic_connections(),
        dependencies=get_dependency_map()
    )


@app.route("/api/knowledge-map")
def knowledge_map_api():
    return jsonify({
        "topics": [
            {
                "id": topic.id,
                "name": topic.name,
                "resource_count": len(topic.resources)
            }
            for topic in Topic.query.all()
        ],
        "connections": get_topic_connections()
    })


# ---------------- KNOWLEDGE GAPS ----------------

@app.route("/gaps")
def gaps():
    return render_template(
        "gaps.html",
        gaps=get_knowledge_gaps(),
        topics=Topic.query.all(),
        connections=get_topic_connections(),
        bridge_path=[]
    )


# ---------------- CONCEPT BRIDGE FINDER ----------------

@app.route("/bridge", methods=["GET", "POST"])
def bridge():
    topics_list = Topic.query.order_by(Topic.name).all()
    path = []

    if request.method == "POST":
        start_id = request.form.get("start_id", type=int)
        end_id = request.form.get("end_id", type=int)

        if start_id and end_id:
            path = find_concept_bridges(start_id, end_id)

    return render_template(
        "gaps.html",
        gaps=get_knowledge_gaps(),
        topics=topics_list,
        connections=get_topic_connections(),
        bridge_path=path
    )


# ---------------- LEARNING ROADMAP ----------------

@app.route("/roadmap", methods=["GET", "POST"])
def roadmap():
    if request.method == "POST":
        prerequisite_id = request.form.get(
            "prerequisite_id", type=int
        )

        dependent_id = request.form.get(
            "dependent_id", type=int
        )

        prerequisite = db.session.get(
            Topic, prerequisite_id
        )

        dependent = db.session.get(
            Topic, dependent_id
        )

        if (
            not prerequisite
            or not dependent
            or prerequisite_id == dependent_id
        ):
            flash("Choose two different valid topics.", "error")

        else:
            duplicate = TopicDependency.query.filter_by(
                prerequisite_id=prerequisite_id,
                dependent_id=dependent_id
            ).first()

            if duplicate:
                flash(
                    "This prerequisite already exists.",
                    "error"
                )
            else:
                db.session.add(
                    TopicDependency(
                        prerequisite_id=prerequisite_id,
                        dependent_id=dependent_id
                    )
                )

                db.session.commit()
                flash("Learning dependency added.", "success")

        return redirect(url_for("roadmap"))

    return render_template(
        "roadmap.html",
        topics=Topic.query.order_by(Topic.name).all(),
        dependencies=get_dependency_map(),
        recommendations=get_next_learning_recommendations()
    )


@app.route(
    "/roadmap/dependency/<int:dependency_id>/delete",
    methods=["POST"]
)
def delete_dependency(dependency_id):
    dependency = db.session.get(
        TopicDependency, dependency_id
    )

    if dependency:
        db.session.delete(dependency)
        db.session.commit()

    return redirect(url_for("roadmap"))


# ---------------- PREREQUISITE CHECK ----------------

@app.route("/prerequisite/<int:topic_id>")
def prerequisite_check(topic_id):
    return jsonify(
        check_learning_prerequisites(topic_id)
    )


# ---------------- ANALYTICS ----------------

@app.route("/analytics")
def analytics():
    return render_template(
        "analytics.html",
        total=Resource.query.count(),
        completed=Resource.query.filter_by(
            status="Completed"
        ).count(),
        learning=Resource.query.filter_by(
            status="Learning"
        ).count(),
        pending=Resource.query.filter_by(
            status="To Learn"
        ).count(),
        topic_count=Topic.query.count(),
        connections=len(get_topic_connections()),
        gaps=len(get_knowledge_gaps()),
        statistics=get_topic_statistics()
    )


# ---------------- SETTINGS ----------------

@app.route("/settings")
def settings():
    return render_template("settings.html")


# ---------------- ERROR HANDLING ----------------

@app.errorhandler(404)
def not_found(error):
    return (
        render_template(
            "base.html",
            error_message="The requested page was not found."
        ),
        404
    )


# ---------------- DATABASE INITIALIZATION ----------------

with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)
