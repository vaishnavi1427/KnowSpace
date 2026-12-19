# KnowSpace – Smart Knowledge Organizer

KnowSpace is a Flask-based knowledge organization platform designed to help users organize learning resources, connect related topics, identify knowledge gaps, and create structured learning roadmaps.

Instead of simply storing bookmarks or notes, KnowSpace focuses on understanding how learning resources relate to one another and helping users navigate their learning journey.

## Features

- **Knowledge Library:** Save, manage, and organize learning resources in one place.
- **Connected Knowledge Map:** Explore relationships between topics and discover connections across learning materials.
- **Knowledge Gap Identification:** Identify topics that need more learning attention based on your organized knowledge.
- **Personalized Learning Roadmaps:** Create structured learning paths to progress through topics.
- **Topic Management:** Organize learning content into meaningful topic categories.
- **Revision Support:** Access organized topics and resources for revision.
- **Learning Analytics:** View insights into your learning resources and topic organization.
- **Dashboard:** Access important learning information from a centralized interface.

## What Makes KnowSpace Different?

Traditional bookmarking applications mainly focus on saving and retrieving links.

KnowSpace goes a step further by combining resource organization, topic relationships, knowledge gap identification, and learning roadmaps in one platform.

Its goal is to help users understand not only what they have saved, but also how their learning materials connect and what they should explore next.

## Application Workflow

1. Add learning resources to the knowledge library.
2. Organize resources under relevant topics.
3. Explore connections between related topics through the knowledge map.
4. Identify areas that need additional learning attention.
5. Follow structured learning roadmaps.
6. Use revision and analytics features to review learning progress.

## Technology Stack

| Component | Technologies |
|---|---|
| Backend | Python, Flask |
| Database | SQLite |
| Database Management | SQLAlchemy |
| Frontend | HTML, CSS, JavaScript |
| Templates | Jinja2 |

## Project Structure

```text
KnowSpace/
│
├── app.py
├── knowledge_engine.py
├── models.py
├── requirements.txt
├── .gitignore
│
├── database/
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js
│
└── templates/
    ├── base.html
    ├── dashboard.html
    ├── analytics.html
    ├── gaps.html
    ├── knowledge_map.html
    ├── library.html
    ├── resource_form.html
    ├── revision.html
    ├── roadmap.html
    ├── settings.html
    └── topics.html
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/vaishnavi1427/KnowSpace.git
cd KnowSpace
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the virtual environment

Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the application

```bash
python app.py
```

Open the local URL displayed in the terminal in your browser.

## Future Enhancements

- AI-powered resource recommendations.
- Advanced semantic relationships between topics.
- Automated learning progress insights.
- Integration with external learning platforms.

## Author

**M. Vaishnavi Krishna**

B.Tech – Computer Science and Engineering

GitHub: [vaishnavi1427](https://github.com/vaishnavi1427)
