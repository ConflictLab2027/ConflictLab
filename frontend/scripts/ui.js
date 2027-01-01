
/*
 * Conflict Lab - Shared UI Utilities
 */

let pendingRequests = 0;
let notificationTimer = null;

function showNotification(message, type = "info") {

    let notification = document.getElementById(
        "app-notification"
    );

    if (!notification) {

        notification = document.createElement("div");

        notification.id = "app-notification";

        notification.setAttribute("role", "status");
        notification.setAttribute("aria-live", "polite");

        document.body.appendChild(notification);
    }

    notification.className =
        "app-notification notification-" + type;

    notification.textContent = message;
    notification.hidden = false;

    clearTimeout(notificationTimer);

    notificationTimer = setTimeout(() => {
        notification.hidden = true;
    }, 5000);
}


function updateLoadingIndicator() {

    let indicator = document.getElementById(
        "global-loading"
    );

    if (!indicator) {

        indicator = document.createElement("div");
        indicator.id = "global-loading";

        indicator.setAttribute("role", "status");
        indicator.setAttribute("aria-label", "Loading");

        document.body.appendChild(indicator);
    }

    indicator.hidden = pendingRequests === 0;
}


async function apiFetch(url, options = {}, timeoutMs = 15000) {

    const controller = new AbortController();

    const timeout = setTimeout(() => {
        controller.abort();
    }, timeoutMs);

    pendingRequests++;

    updateLoadingIndicator();

    try {

        const response = await fetch(url, {
            cache: "no-store",
            ...options,
            signal: controller.signal
        });

        if (response.status >= 500) {
            showNotification(
                "Server error. Please try again.",
                "error"
            );
        }

        return response;

    } catch (error) {

        const message = error.name === "AbortError"
            ? "Request timed out. Please try again."
            : "Unable to connect to Conflict Lab backend.";

        showNotification(message, "error");

        throw new Error(message);

    } finally {

        clearTimeout(timeout);

        pendingRequests = Math.max(
            0, pendingRequests - 1
        );

        updateLoadingIndicator();
    }
}


window.addEventListener("offline", () => {
    showNotification(
        "Network connection unavailable.",
        "warning"
    );
});


window.addEventListener("online", () => {
    showNotification(
        "Network connection restored.",
        "success"
    );
});


window.addEventListener("unhandledrejection", event => {

    console.error(event.reason);

    showNotification(
        "An unexpected application error occurred.",
        "error"
    );
});
