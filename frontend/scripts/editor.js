
/*
 * Conflict Lab - Monaco Code Workspace
 */

let codeEditor = null;
let editorDraft = "";
let repositoryPreview = false;
let fileRequestId = 0;
let currentFileName = "main.py";
let monacoPromise = null;

function renderCodeWorkspace() {
    return `
        <div class="breadcrumb">
            Workspace / Code Workspace
        </div>

        <div class="dashboard-heading">
            <div>
                <h1>Code Workspace</h1>
                <p class="page-description">
                    Write and inspect Python source code.
                </p>
            </div>

            <button class="btn btn-primary"
                    onclick="downloadCode()">
                Download File
            </button>
        </div>

        <section class="editor-layout">

            <aside class="editor-explorer">
                <h3>Explorer</h3>

                <label for="editor-workspace-select">
                    Workspace
                </label>

                <select id="editor-workspace-select"
                        style="width:100%; margin:10px 0;"
                        onchange="loadRepositoryExplorer()">
                    <option value="scratch">Scratch Workspace</option>
                    <option value="original">Original Repository</option>
                    <option value="agent_a">Agent A</option>
                    <option value="agent_b">Agent B</option>
                </select>

                <button class="btn btn-secondary"
                        style="width:100%; margin-bottom:12px;"
                        onclick="loadRepositoryExplorer()">
                    Refresh Files
                </button>

                <p id="explorer-project"
                   class="text-muted text-small"></p>

                <div id="repository-file-tree"
                     style="overflow:auto; max-height:500px;">
                    <div class="editor-file">main.py</div>
                </div>

                <p id="explorer-status"
                   class="text-muted text-small"
                   aria-live="polite">
                    Scratch workspace
                </p>
            </aside>

            <div class="editor-panel">

                <div class="editor-tab" id="editor-current-file">
                    main.py
                </div>

                <div id="monaco-editor">
                    Loading code editor...
                </div>

                <div class="editor-status">
                    <span id="editor-language">Python</span>
                    <span id="editor-position">
                        Ln 1, Col 1
                    </span>
                    <span>UTF-8</span>
                    <span>Spaces: 4</span>
                </div>

            </div>

        </section>

        <p class="page-description text-small">
            Scratch mode is editable. Repository previews are read-only.
        </p>
    `;
}


function loadMonaco() {

    if (window.monaco?.editor) {
        return Promise.resolve();
    }

    if (monacoPromise) return monacoPromise;

    monacoPromise = new Promise((resolve, reject) => {

        const script = document.createElement("script");

        script.src =
            "/assets/monaco/package/min/vs/loader.js";

        script.onload = () => {

            require.config({
                paths: {
                    vs: "/assets/monaco/package/min/vs"
                }
            });

            require(
                ["vs/editor/editor.main"],
                resolve,
                reject
            );
        };

        script.onerror = reject;

        document.head.appendChild(script);
    });

    monacoPromise = monacoPromise.catch(error => {
        monacoPromise = null;
        throw error;
    });

    return monacoPromise;
}


async function initializeCodeWorkspace() {

    const container = document.getElementById(
        "monaco-editor"
    );

    if (!container) return;

    try {

        await loadMonaco();

        if (!container.isConnected) return;

        container.replaceChildren();

        repositoryPreview = false;
        currentFileName = "main.py";

        codeEditor = monaco.editor.create(container, {

            value: editorDraft,

            language: "python",

            theme: getTheme() === "dark" ? "vs-dark" : "vs",

            automaticLayout: true,

            fontSize: 14,

            fontFamily: "Consolas, monospace",

            lineNumbers: "on",

            tabSize: 4,

            insertSpaces: true,

            minimap: {
                enabled: true
            },

            wordWrap: "off",

            scrollBeyondLastLine: false,

            bracketPairColorization: {
                enabled: true
            }
        });

        codeEditor.onDidChangeModelContent(() => {
            if (!repositoryPreview) {
                editorDraft = codeEditor.getValue();
            }
        });

        codeEditor.onDidChangeCursorPosition(event => {

            const position = document.getElementById(
                "editor-position"
            );

            if (position) {
                position.textContent =
                    `Ln ${event.position.lineNumber}, ` +
                    `Col ${event.position.column}`;
            }
        });

    } catch (error) {

        if (container.isConnected) {
            container.textContent =
                "Unable to load Monaco Editor. " +
                "Check the local installation.";
        }

        console.error(error);
    }
}


function disposeCodeWorkspace() {

    if (codeEditor) {

        if (!repositoryPreview) {
            editorDraft = codeEditor.getValue();
        }

        repositoryPreview = false;
        fileRequestId++;

        const model = codeEditor.getModel();

        codeEditor.dispose();

        if (model) model.dispose();

        codeEditor = null;
    }
}


function downloadCode() {

    if (!codeEditor || !currentFileName) return;

    const blob = new Blob(
        [codeEditor.getValue()],
        { type: "text/x-python;charset=utf-8" }
    );

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;
    link.download = currentFileName;

    document.body.appendChild(link);

    link.click();
    link.remove();

    setTimeout(() => URL.revokeObjectURL(url), 1000);
}


let explorerRequestId = 0;

async function loadRepositoryExplorer() {

    const selector = document.getElementById("editor-workspace-select");
    const tree = document.getElementById("repository-file-tree");
    const status = document.getElementById("explorer-status");
    const projectLabel = document.getElementById("explorer-project");

    if (!selector || !tree || !status || !projectLabel) return;

    const requestId = ++explorerRequestId;
    const workspace = selector.value;

    resetEditorPreview(workspace);

    tree.replaceChildren();
    projectLabel.textContent = "";

    if (workspace === "scratch") {

        const file = document.createElement("div");

        file.className = "editor-file";
        file.textContent = "main.py";

        tree.appendChild(file);

        status.textContent = "Scratch workspace";

        return;
    }

    const projectId = localStorage.getItem(
        "conflictlab_active_project"
    );

    if (!projectId) {
        status.textContent = "Select a project from Projects first.";
        return;
    }

    status.textContent = "Loading repository files...";

    const isCurrent = () =>
        tree.isConnected &&
        requestId === explorerRequestId &&
        selector.value === workspace &&
        localStorage.getItem("conflictlab_active_project") === projectId;

    try {

        const projectResponse = await apiFetch(
            `/api/projects/${projectId}`,
            { cache: "no-store" }
        );

        if (!projectResponse.ok) {
            throw new Error("Selected project unavailable.");
        }

        const project = await projectResponse.json();

        if (!isCurrent()) return;

        projectLabel.textContent = project.name;

        const response = await apiFetch(
            `/api/files/project/${projectId}/tree?workspace=${encodeURIComponent(workspace)}`,
            { cache: "no-store" }
        );

        const data = await response.json();

        if (!isCurrent()) return;

        if (!response.ok) {
            throw new Error(
                typeof data.detail === "string"
                    ? data.detail
                    : "Unable to load repository."
            );
        }

        renderRepositoryTree(data.tree, tree);

        status.textContent =
            `${data.file_count} files | ` +
            `${data.directory_count} folders | Read-only`;

    } catch (error) {

        if (isCurrent()) {
            tree.replaceChildren();
            status.textContent = error.message;
        }
    }
}


function renderRepositoryTree(nodes, container) {

    for (const node of nodes) {

        if (node.type === "directory") {

            const folder = document.createElement("details");
            const label = document.createElement("summary");
            const children = document.createElement("div");

            label.textContent = node.name;
            label.style.cursor = "pointer";

            children.style.paddingLeft = "14px";

            folder.appendChild(label);
            folder.appendChild(children);

            renderRepositoryTree(node.children, children);

            container.appendChild(folder);

        } else if (node.type === "file") {

            const file = document.createElement("button");

            file.type = "button";
            file.className = "editor-file";
            file.textContent = node.name;
            file.title = node.path;

            file.style.width = "100%";
            file.style.textAlign = "left";

            file.addEventListener("click", () => {
                openRepositoryFile(node.path);
            });

            container.appendChild(file);
        }
    }
}


function resetEditorPreview(workspace) {

    fileRequestId++;

    if (!codeEditor) return;

    if (!repositoryPreview) {
        editorDraft = codeEditor.getValue();
    }

    repositoryPreview = workspace !== "scratch";

    codeEditor.updateOptions({
        readOnly: repositoryPreview
    });

    codeEditor.setValue(
        repositoryPreview ? "" : editorDraft
    );

    monaco.editor.setModelLanguage(
        codeEditor.getModel(),
        repositoryPreview ? "plaintext" : "python"
    );

    currentFileName = repositoryPreview ? "" : "main.py";

    document.getElementById("editor-current-file").textContent =
        repositoryPreview ? "Select a repository file" : "main.py";

    document.getElementById("editor-language").textContent =
        repositoryPreview ? "Read-only" : "Python";
}


async function openRepositoryFile(relativePath) {

    const selector = document.getElementById("editor-workspace-select");
    const status = document.getElementById("explorer-status");

    if (!selector || !status || !codeEditor) return;

    const workspace = selector.value;
    const projectId = localStorage.getItem("conflictlab_active_project");

    if (!projectId || workspace === "scratch") return;

    const requestId = ++fileRequestId;
    const editor = codeEditor;

    const isCurrent = () =>
        selector.isConnected &&
        codeEditor === editor &&
        requestId === fileRequestId &&
        selector.value === workspace &&
        localStorage.getItem("conflictlab_active_project") === projectId;

    status.textContent = `Opening ${relativePath}...`;

    try {

        const params = new URLSearchParams({
            workspace: workspace,
            path: relativePath
        });

        const response = await apiFetch(
            `/api/files/project/${projectId}/content?${params}`,
            { cache: "no-store" }
        );

        const data = await response.json();

        if (!isCurrent()) return;

        if (!response.ok) {
            throw new Error(
                typeof data.detail === "string"
                    ? data.detail
                    : "Unable to open file."
            );
        }

        repositoryPreview = true;

        editor.updateOptions({ readOnly: true });

        editor.setValue(data.content);

        monaco.editor.setModelLanguage(
            editor.getModel(),
            data.language
        );

        currentFileName = data.name;

        document.getElementById("editor-current-file").textContent =
            data.path;

        document.getElementById("editor-language").textContent =
            data.language + " | Read-only";

        status.textContent =
            `${data.path} | ${data.line_count} lines | Read-only`;

    } catch (error) {

        if (isCurrent()) {
            status.textContent = error.message;
        }
    }
}
