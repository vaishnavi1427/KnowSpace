
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

resource_topics = db.Table(
    "resource_topics",
    db.Column("resource_id", db.Integer, db.ForeignKey("resource.id"), primary_key=True),
    db.Column("topic_id", db.Integer, db.ForeignKey("topic.id"), primary_key=True)
)

resource_tags = db.Table(
    "resource_tags",
    db.Column("resource_id", db.Integer, db.ForeignKey("resource.id"), primary_key=True),
    db.Column("tag_id", db.Integer, db.ForeignKey("tag.id"), primary_key=True)
)


class Resource(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    url = db.Column(db.String(1000))
    description = db.Column(db.Text)
    resource_type = db.Column(db.String(50), default="Article")
    status = db.Column(db.String(30), default="To Learn")
    is_favourite = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_reviewed = db.Column(db.DateTime)

    topics = db.relationship(
        "Topic",
        secondary=resource_topics,
        back_populates="resources"
    )

    tags = db.relationship(
        "Tag",
        secondary=resource_tags,
        back_populates="resources"
    )


class Topic(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)

    resources = db.relationship(
        "Resource",
        secondary=resource_topics,
        back_populates="topics"
    )


class Tag(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)

    resources = db.relationship(
        "Resource",
        secondary=resource_tags,
        back_populates="tags"
    )


class TopicConnection(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    source_id = db.Column(db.Integer, db.ForeignKey("topic.id"), nullable=False)
    target_id = db.Column(db.Integer, db.ForeignKey("topic.id"), nullable=False)
    relationship_type = db.Column(db.String(50), default="Related")
    strength = db.Column(db.Float, default=0.0)

    source = db.relationship("Topic", foreign_keys=[source_id])
    target = db.relationship("Topic", foreign_keys=[target_id])


class TopicDependency(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    prerequisite_id = db.Column(db.Integer, db.ForeignKey("topic.id"), nullable=False)
    dependent_id = db.Column(db.Integer, db.ForeignKey("topic.id"), nullable=False)

    prerequisite = db.relationship("Topic", foreign_keys=[prerequisite_id])
    dependent = db.relationship("Topic", foreign_keys=[dependent_id])


class RevisionHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    resource_id = db.Column(db.Integer, db.ForeignKey("resource.id"), nullable=False)
    reviewed_at = db.Column(db.DateTime, default=datetime.utcnow)

    resource = db.relationship(
        "Resource",
        backref=db.backref("revision_history", cascade="all, delete-orphan")
    )
