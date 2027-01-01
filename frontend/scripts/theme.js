
function getTheme() {
    return localStorage.getItem("conflictlab_theme") === "dark"
        ? "dark"
        : "light";
}

function applyTheme(theme) {

    document.documentElement.dataset.theme = theme;

    localStorage.setItem("conflictlab_theme", theme);

    const button = document.getElementById("theme-toggle");

    if (button) {
        button.textContent =
            theme === "dark" ? "Light mode" : "Dark mode";

        button.setAttribute(
            "aria-pressed",
            String(theme === "dark")
        );
    }

    if (window.monaco?.editor) {
        monaco.editor.setTheme(
            theme === "dark" ? "vs-dark" : "vs"
        );
    }
}

function toggleTheme() {
    applyTheme(getTheme() === "dark" ? "light" : "dark");
}

function initializeTheme() {

    if (!document.getElementById("theme-toggle")) {

        const button = document.createElement("button");

        button.id = "theme-toggle";
        button.type = "button";
        button.className = "btn btn-secondary theme-toggle";
        button.onclick = toggleTheme;

        document.body.appendChild(button);
    }

    applyTheme(getTheme());
}

document.documentElement.dataset.theme = getTheme();

if (document.readyState === "loading") {
    document.addEventListener(
        "DOMContentLoaded",
        initializeTheme
    );
} else {
    initializeTheme();
}
