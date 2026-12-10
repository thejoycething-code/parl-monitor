function getAntiForgeryToken() {
    var token = $('meta[name="request-verification-token"]').attr('content');
    return token || '';
}

function get
...
async function loadHtmlFragments() {
        // Abort any ongoing fetches
        if (activeAbortController) {
            activeAbortController.abort();
        }

        // Create a new AbortController
        activeAbortController = new AbortController();
        const signal = activeAbortController.signal;

        // Clear previous cache to avoid memory issues
        fragmentCache.clear();

        // Reset fragment loading counters
        totalFragmentsToLoad = 0;
        loadedFragments = 0;

        //revise
        const section = sectionParam || "";
        const showQuestion = showQuestionParam;

        const currentUrl = new URL(window.location.href);
        const baseUrl = `${currentUrl.protocol}//${currentUrl.host}${currentUrl.pathname}`;

        let ajaxUrl = `${baseUrl}/ajax/file-content?section=${encodeURIComponent(section)}`;
        if (showQuestion) {
            ajaxUrl += `&showQuestion=true`;
        }



        try {
            const antiHeaders = { 'RequestVerificationToken': getAntiForgeryToken() };
            const response = await fetch(ajaxUrl, { signal, headers: antiHeaders });
            if (!response.ok) {
                throw new Error(`HTTP error! Status: ${response.status}`);
            }

            // Check the response header for any missing content
            const responseHeader = response.headers.get("X-Sections-Missing-Html");
            if (responseHeader) {
                const sectionsMissingHtml = JSON.parse(responseHeader);
                // Display bootstrap error banner
                sectionsMissingHtml.forEach((item) => {
                    showAlertBanner($.i18n('loading-error-message', item));
                });
            }

            const reader = response.body.getReader();
            const decoder = new TextDecoder();

            let firstFragmentLoaded = false;
            let buffer = ""; // Buffer for accumulating incomplete JSON chunks
            let done = false;
            let fragmentKeys = [];

            while (!done) {
                const result = await reader.read();
                done = result.done;
                if (done) break;

                buffer += decoder.decode(result.value, { stream: true });

                // Process all complete JSON objects in the buffer
                let boundary = buffer.lastIndexOf("\n");
                if (boundary !== -1) {
                    let completeFragment = buffer.substring(0, boundary);
                    // Store remaining incomplete JSON from the next json object
                    buffer = buffer.substring(boundary + 1);

                    // Process each JSON object
                    completeFragment.split("\n").forEach((jsonString) => {
                        if (jsonString.trim()) {
                            try {
                                let { key, content } = JSON.parse(jsonString);
                                totalFragmentsToLoad++;

                                // Save fragment key for later reference
                                fragmentKeys.push(key);

                                // Cache the content
                                fragmentCache.set(key, content);

                                if (!firstFragmentLoaded) {
                                    const sanitizedContent = DOMPurify.sanitize(content);
                                    fileContentDiv.innerHTML = sanitizedContent;
                                    firstFragmentLoaded = true;
                                    loadedFragments++;
                                } else {
                                    // Create lazy loading placeholder for other fragments
                                    createLazyLoadingPlaceholder(key);
                                }
                            } catch (error) {
                                console.error("JSON parse error:", error, "for fragment:", jsonString);
                            }
                        }
                    });
                }
            }

            // Process any remaining buffer after EOF
            if (buffer.trim()) {
                try {
                    let { key, content } = JSON.parse(buffer);
                    totalFragmentsToLoad++;
                    fragmentKeys.push(key);
                    fragmentCache.set(key, content);

                    if (!firstFragmentLoaded) {
                        var sanitizedContent = DOMPurify.sanitize(content);
                        fileContentDiv.innerHTML = sanitizedContent;
                        loadedFragments++;
                    } else {
                        createLazyLoadingPlaceholder(key);
                    }
                } catch (error) {
                    console.error("JSON parse error on final fragment:", error);
                }
            }

            // If we only have one fragment, mark as fully loaded now
            if (totalFragmentsToLoad === 1) {
                hideLoadingSpinners();
                $('#loading-spinner').addClass('loaded');
                $('#file-content').addClass('loaded');
            } else {
                // Setup intersection observer for lazy loading
                setupLazyLoading();
            }

            // Update section display after loading all the html fragments
            updateSectionsDisplay();
        } catch (error) {
            if (error.name === 'AbortError') {
                console.log("Loading aborted");
            } else {
                console.error("Error loading file content:", error);
            }
            // Make sure to hide loading indicators even on error
            hideLoadingSpinners();
            $('#loading-spinner').addClass('loaded');
            $('#file-content').addClass('loaded');
        }
    }

    