/**
 * The "Get Insights" button on the dashboard (social/partials/dashboard/ai_insights.html).
 *
 * Asks the server for a new AI summary, which takes a few seconds, and shows it without a page reload.
 * The server answers {content: "<p>sanitised HTML</p>"}, or {error: "message"} with an error status.
 */
const button = document.getElementById('generate-summary');
const container = document.getElementById('ai-summary');

button?.addEventListener('click', async () => {
    button.disabled = true;
    button.textContent = 'Generating...';

    try {
        const response = await fetch(button.dataset.url, {
            method: 'POST',
            headers: { 'X-CSRFToken': button.dataset.csrfToken },
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error);

        container.innerHTML = `
            <div class="prose max-w-none text-sm sm:text-base">${data.content}</div>
            <p class="text-sm text-gray-500 mt-2">Generated just now</p>`;
    } catch (error) {
        console.error(error);
        // textContent, not innerHTML: an error message is never markup.
        container.textContent = `Could not generate insights. ${error.message}`;
    } finally {
        button.disabled = false;
        button.textContent = 'Generate New Summary';
    }
});
