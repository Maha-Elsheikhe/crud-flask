/*
  script.js — Weather App Frontend Logic
  ========================================
  Handles:
    - Clear-history button with a fetch() call (no page reload).
    - Subtle entrance animations.
    - Input auto-focus.
*/

document.addEventListener("DOMContentLoaded", () => {
    // ── Auto-focus the city input on the home page ───────────
    const cityInput = document.getElementById("city-input");
    if (cityInput) {
        cityInput.focus();
    }

    // ── Clear History Button ─────────────────────────────────
    const clearBtn = document.getElementById("clear-history-btn");
    if (clearBtn) {
        clearBtn.addEventListener("click", async () => {
            // Ask for confirmation
            const confirmed = confirm("Are you sure you want to clear all search history?");
            if (!confirmed) return;

            try {
                const response = await fetch("/api/clear-history", {
                    method: "POST",
                });

                if (response.ok) {
                    // Animate cards out, then remove them
                    const grid = document.getElementById("history-grid");
                    const section = document.getElementById("history-section");

                    if (grid) {
                        const cards = grid.querySelectorAll(".history-card");
                        cards.forEach((card, i) => {
                            card.style.transition = `opacity 0.3s ease ${i * 0.04}s, transform 0.3s ease ${i * 0.04}s`;
                            card.style.opacity = "0";
                            card.style.transform = "translateY(10px) scale(0.95)";
                        });

                        // After animation, replace with empty state
                        setTimeout(() => {
                            section.innerHTML = `
                                <div class="history-header">
                                    <h2>
                                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                            <polyline points="12 8 12 12 14 14"/>
                                            <circle cx="12" cy="12" r="10"/>
                                        </svg>
                                        Recent Searches
                                    </h2>
                                </div>
                                <p class="empty-state">No searches yet. Try searching for a city above!</p>
                            `;
                            section.style.animation = "fade-in-up 0.4s ease both";
                        }, cards.length * 40 + 300);
                    }
                }
            } catch (error) {
                console.error("Failed to clear history:", error);
            }
        });
    }

    // ── Add loading state to search button on submit ─────────
    const form = document.getElementById("search-form");
    const searchBtn = document.getElementById("search-btn");

    if (form && searchBtn) {
        form.addEventListener("submit", () => {
            // Only add loading if input is not empty
            if (cityInput && cityInput.value.trim()) {
                searchBtn.disabled = true;
                searchBtn.innerHTML = `
                    <span>Searching…</span>
                    <svg class="spinner" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" style="animation: spin 0.8s linear infinite;">
                        <circle cx="12" cy="12" r="10" stroke-dasharray="50" stroke-linecap="round"/>
                    </svg>
                `;
                // Add spinner animation dynamically
                const style = document.createElement("style");
                style.textContent = "@keyframes spin { to { transform: rotate(360deg); } }";
                document.head.appendChild(style);
            }
        });
    }

    // ── Auto-dismiss error after 8 seconds ──────────────────
    const errorAlert = document.getElementById("error-alert");
    if (errorAlert) {
        setTimeout(() => {
            errorAlert.style.transition = "opacity 0.4s ease, transform 0.4s ease";
            errorAlert.style.opacity = "0";
            errorAlert.style.transform = "translateY(-10px)";
            setTimeout(() => errorAlert.remove(), 400);
        }, 8000);
    }
});
