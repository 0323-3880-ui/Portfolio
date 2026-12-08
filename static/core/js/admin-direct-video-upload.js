(() => {
    const MAX_VIDEO_SIZE = 250 * 1024 * 1024;
    const CHUNK_SIZE = 6 * 1024 * 1024;
    const VIDEO_EXTENSIONS = [".mp4", ".webm"];

    function csrfToken() {
        const token = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
        return token ? decodeURIComponent(token[1]) : "";
    }

    function friendlySize(bytes) {
        return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
    }

    function errorMessage(payload) {
        if (payload?.error) return payload.error;
        if (!payload?.errors) return "The project could not be published.";
        return Object.entries(payload.errors)
            .map(([field, errors]) => `${field}: ${errors.map((error) => error.message).join(" ")}`)
            .join(" ");
    }

    function initialiseDirectVideoUpload() {
        const target = document.querySelector("#id_file[data-cloudinary-signature-url]");
        if (!target) return;

        const row = target.closest(".form-row") || target.parentElement;
        const signatureUrl = target.dataset.cloudinarySignatureUrl;
        const createUrl = target.dataset.projectCreateUrl;
        const existingAttachUrl = target.dataset.projectAttachUrl;
        const control = row.querySelector("[data-direct-video-upload]") || target.parentElement.querySelector("[data-direct-video-upload]");
        const form = target.closest("form");
        if (!control || !form) return;

        const picker = control.querySelector("[data-direct-video-file]");
        const status = control.querySelector("[data-direct-video-status]");
        const reference = control.querySelector("[data-direct-video-reference]");
        const remove = control.querySelector("[data-direct-video-remove]");
        let operationInProgress = false;
        let publishedProject = null;

        row.hidden = false;
        status.textContent = target.value
            ? "A video is already attached. Choose a new file to replace it."
            : "Choose an MP4 or WebM video (maximum 250 MB). The project can be published while the video uploads.";
        remove.hidden = !target.value;

        function selectedFile() {
            return picker.files[0] || null;
        }

        function validateFile(file) {
            const extension = `.${file.name.split(".").pop().toLowerCase()}`;
            if (!VIDEO_EXTENSIONS.includes(extension)) throw new Error("Choose an MP4 or WebM video.");
            if (file.size > MAX_VIDEO_SIZE) throw new Error("The video must be 250 MB or smaller.");
        }

        function setBusy(isBusy) {
            operationInProgress = isBusy;
            picker.disabled = isBusy;
            form.querySelectorAll('input[type="submit"], button[type="submit"]').forEach((button) => {
                button.disabled = isBusy;
            });
        }

        function createPayload(filePart, signature) {
            const payload = new FormData();
            payload.append("file", filePart);
            payload.append("api_key", signature.api_key);
            payload.append("timestamp", signature.timestamp);
            payload.append("folder", signature.folder);
            payload.append("signature", signature.signature);
            return payload;
        }

        function sendUpload(payload, signature, headers = {}) {
            return new Promise((resolve, reject) => {
                const request = new XMLHttpRequest();
                request.open("POST", `https://api.cloudinary.com/v1_1/${encodeURIComponent(signature.cloud_name)}/video/upload`);
                Object.entries(headers).forEach(([name, value]) => request.setRequestHeader(name, value));
                request.addEventListener("load", () => {
                    let responseBody = {};
                    try {
                        responseBody = JSON.parse(request.responseText || "{}");
                    } catch (_error) {
                        reject(new Error("Cloudinary returned an unreadable upload response."));
                        return;
                    }
                    if (request.status < 200 || request.status >= 300) {
                        reject(new Error(responseBody.error?.message || "Cloudinary could not upload the video."));
                        return;
                    }
                    resolve(responseBody);
                });
                request.addEventListener("error", () => reject(new Error("The video upload could not reach Cloudinary.")));
                request.send(payload);
            });
        }

        async function uploadInChunks(file, signature) {
            const uploadId = crypto.randomUUID();
            let uploaded;
            for (let start = 0; start < file.size; start += CHUNK_SIZE) {
                const end = Math.min(start + CHUNK_SIZE, file.size);
                status.textContent = `Project published. Uploading ${friendlySize(file.size)} to Cloudinary...`;
                uploaded = await sendUpload(createPayload(file.slice(start, end, file.type), signature), signature, {
                    "Content-Range": `bytes ${start}-${end - 1}/${file.size}`,
                    "X-Unique-Upload-Id": uploadId,
                });
            }
            return uploaded;
        }

        async function uploadVideo(file) {
            validateFile(file);
            status.textContent = "Project published. Preparing the secure Cloudinary upload...";
            const signatureResponse = await fetch(signatureUrl, {
                method: "POST",
                credentials: "same-origin",
                headers: { "X-CSRFToken": csrfToken(), Accept: "application/json" },
            });
            const signature = await signatureResponse.json();
            if (!signatureResponse.ok) throw new Error(signature.error || "Could not start the video upload.");

            status.textContent = `Project published. Uploading ${friendlySize(file.size)} to Cloudinary...`;
            const uploaded = file.size > 100 * 1024 * 1024
                ? await uploadInChunks(file, signature)
                : await sendUpload(createPayload(file, signature), signature);
            if (!uploaded.public_id) throw new Error("Cloudinary did not return a video reference.");
            return uploaded.public_id;
        }

        async function postForm(url, formData) {
            const response = await fetch(url, {
                method: "POST",
                credentials: "same-origin",
                headers: { "X-CSRFToken": csrfToken(), Accept: "application/json" },
                body: formData,
            });
            const payload = await response.json().catch(() => ({}));
            if (!response.ok) throw new Error(errorMessage(payload));
            return payload;
        }

        async function publishProject() {
            if (publishedProject) return publishedProject;
            const projectData = new FormData(form);
            // File bytes never go through Vercel. Cloudinary receives them directly.
            projectData.set("file", "");
            status.textContent = "Publishing the project...";
            publishedProject = await postForm(createUrl, projectData);
            return publishedProject;
        }

        async function attachVideo(attachUrl, publicId) {
            const data = new FormData();
            data.append("public_id", publicId);
            return postForm(attachUrl, data);
        }

        picker.addEventListener("change", () => {
            const file = selectedFile();
            if (!file) return;
            target.value = "";
            if (reference) reference.value = "";
            remove.hidden = true;
            try {
                validateFile(file);
                status.textContent = `${file.name} (${friendlySize(file.size)}) is ready. Click Save to publish the project; the video will attach afterward.`;
            } catch (error) {
                picker.value = "";
                status.textContent = error.message;
            }
        });

        // A completed upload can be recovered even if the browser was closed
        // before its automatic attach request completed. The actual form value
        // remains hidden so Django only receives the validated public ID.
        if (reference) {
            reference.addEventListener("input", () => {
                const publicId = reference.value.trim();
                target.value = publicId;
                if (publicId) {
                    picker.value = "";
                    remove.hidden = false;
                    status.textContent = "Cloudinary video ID ready. Click Save to attach it to this project.";
                }
            });
        }

        remove.addEventListener("click", () => {
            target.value = "";
            picker.value = "";
            if (reference) reference.value = "";
            remove.hidden = true;
            status.textContent = "The video will be removed when you save this project.";
        });

        form.addEventListener("submit", async (event) => {
            const file = selectedFile();
            if (!file || (!createUrl && !existingAttachUrl)) return;
            event.preventDefault();
            if (operationInProgress) return;
            if (!form.reportValidity()) return;

            setBusy(true);
            try {
                const project = createUrl ? await publishProject() : { attach_url: existingAttachUrl };
                const publicId = await uploadVideo(file);
                await attachVideo(project.attach_url, publicId);
                target.value = publicId;
                remove.hidden = false;
                status.textContent = "Video upload complete. The project is published in Works.";
                if (project.change_url) window.location.assign(project.change_url);
            } catch (error) {
                status.textContent = error.message || "The project could not be published. Try again.";
            } finally {
                setBusy(false);
            }
        });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initialiseDirectVideoUpload, { once: true });
    } else {
        initialiseDirectVideoUpload();
    }
})();
