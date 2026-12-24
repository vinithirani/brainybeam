document.addEventListener("DOMContentLoaded", function () {
    // Auto-dismiss non-error flash messages after 5 seconds
    const alerts = document.querySelectorAll(".sh-auto-dismiss");
    alerts.forEach(function (alertEl) {
        window.setTimeout(function () {
            if (window.bootstrap && window.bootstrap.Alert) {
                const bsAlert = window.bootstrap.Alert.getOrCreateInstance(alertEl);
                bsAlert.close();
            }
        }, 5000);
    });

    // Clear search input smoothly when reset button is clicked
    const clearSearchBtn = document.querySelector("[data-clear-search]");
    if (clearSearchBtn) {
        clearSearchBtn.addEventListener("click", function () {
            const targetUrl = clearSearchBtn.getAttribute("data-clear-search");
            if (targetUrl) {
                window.location.href = targetUrl;
            }
        });
    }
});
