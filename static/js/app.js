
document.addEventListener("DOMContentLoaded", function () {
    initializeSearch();
    initializeConfirmations();
    initializeCharts();
    initializeKnowledgeMap();
});


function initializeSearch() {
    const searchInputs = document.querySelectorAll("[data-search]");

    searchInputs.forEach(function (input) {
        input.addEventListener("input", function () {
            const target = document.querySelector(input.dataset.search);

            if (!target) return;

            const query = input.value.toLowerCase().trim();
            const items = target.querySelectorAll("[data-search-item]");

            items.forEach(function (item) {
                const text = item.textContent.toLowerCase();
                item.style.display = text.includes(query) ? "" : "none";
            });
        });
    });
}


function initializeConfirmations() {
    const forms = document.querySelectorAll("[data-confirm]");

    forms.forEach(function (form) {
        form.addEventListener("submit", function (event) {
            const message = form.dataset.confirm || "Are you sure?";

            if (!confirm(message)) {
                event.preventDefault();
            }
        });
    });
}


function initializeCharts() {
    if (typeof Chart === "undefined") return;

    document.querySelectorAll("canvas[data-chart]").forEach(function (canvas) {
        let config;

        try {
            config = JSON.parse(canvas.dataset.chart);
        } catch (error) {
            console.error("Invalid chart configuration:", error);
            return;
        }

        new Chart(canvas, config);
    });
}


function initializeKnowledgeMap() {
    const container = document.getElementById("knowledge-map");

    if (!container) return;

    const dataElement = document.getElementById("knowledge-map-data");

    if (!dataElement) return;

    let data;

    try {
        data = JSON.parse(dataElement.textContent);
    } catch (error) {
        console.error("Unable to read knowledge map data:", error);
        return;
    }

    const topics = data.topics || [];
    const connections = data.connections || [];

    if (topics.length === 0) {
        container.innerHTML =
            '<div class="empty-state"><h3>No topics yet</h3><p>Create topics and connect your learning resources to build your knowledge map.</p></div>';
        return;
    }

    const width = Math.max(container.clientWidth, 320);
    const height = 420;
    const centerX = width / 2;
    const centerY = height / 2;
    const radius = Math.min(width, height) * 0.34;

    const positions = {};

    topics.forEach(function (topic, index) {
        const angle = (2 * Math.PI * index / topics.length) - Math.PI / 2;

        positions[topic.id] = {
            x: centerX + radius * Math.cos(angle),
            y: centerY + radius * Math.sin(angle)
        };
    });

    const svgNS = "http://www.w3.org/2000/svg";

    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
    svg.setAttribute("width", "100%");
    svg.setAttribute("height", height);

    connections.forEach(function (connection) {
        const source = positions[connection.source];
        const target = positions[connection.target];

        if (!source || !target) return;

        const line = document.createElementNS(svgNS, "line");

        line.setAttribute("x1", source.x);
        line.setAttribute("y1", source.y);
        line.setAttribute("x2", target.x);
        line.setAttribute("y2", target.y);
        line.setAttribute("stroke", "#aaa5df");
        line.setAttribute("stroke-width", Math.max(1, connection.strength / 25));

        svg.appendChild(line);
    });

    topics.forEach(function (topic) {
        const position = positions[topic.id];

        const circle = document.createElementNS(svgNS, "circle");
        circle.setAttribute("cx", position.x);
        circle.setAttribute("cy", position.y);
        circle.setAttribute("r", 9);
        circle.setAttribute("fill", "#6254d9");

        const label = document.createElementNS(svgNS, "text");
        label.setAttribute("x", position.x);
        label.setAttribute("y", position.y + 27);
        label.setAttribute("text-anchor", "middle");
        label.setAttribute("font-size", "12");
        label.setAttribute("fill", "#202238");
        label.textContent = topic.name;

        svg.appendChild(circle);
        svg.appendChild(label);
    });

    container.innerHTML = "";
    container.appendChild(svg);
}
