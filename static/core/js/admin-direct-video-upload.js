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

    function initialiseDirectVideoUpload() {
        const target = document.querySelector("#id_file[data-cloudinary-signature-url]");
        if (!target) return;

        const row = target.closest(".form-row") || target.parentElement;
        const category = document.getElementById("id_category");
        const signatureUrl = target.dataset.cloudinarySignatureUrl;
        const control = target.parentElement.querySelector("[data-direct-video-upload]");
        if (!control) return;

        const picker = control.querySelector("[data-direct-video-file]");
        const status = control.querySelector("[data-direct-video-status]");
        const remove = control.querySelector("[data-direct-video-remove]");
        const progressWrap = control.querySelector("[data-direct-video-progress-wrap]");
        const progress = control.querySelector("[data-direct-video-progress]");
        const percent = control.querySelector("[data-direct-video-percent]");
        const form = target.closest("form");
        let uploadInProgress = false;
        let uploadedCurrentSelection = false;
        let pendingSubmitter = null;

        status.textContent = "Choose an MP4 or WebM video (maximum 250 MB), then save this project to upload it.";

        function setProgress(value, visible = true) {
            const percentage = Math.max(0, Math.min(100, Math.round(value * 100)));
            progressWrap.hidden = !visible;
            progress.value = percentage;
            percent.textContent = `${percentage}%`;
        }

        function updateVideoStatus() {
            row.hidden = false;
            if (target.value && !picker.files.length) {
                status.textContent = "A video is already attached. Choose a new file to replace it.";
                remove.hidden = false;
            }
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

        function sendUpload(payload, signature, { headers = {}, onProgress } = {}) {
            return new Promise((resolve, reject) => {
                const request = new XMLHttpRequest();
                request.open("POST", `https://api.cloudinary.com/v1_1/${encodeURIComponent(signature.cloud_name)}/video/upload`);
                Object.entries(headers).forEach(([name, value]) => request.setRequestHeader(name, value));
                request.upload.addEventListener("progress", (event) => {
                    if (event.lengthComputable && onProgress) onProgress(event.loaded / event.total);
                });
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
                status.textContent = `Uploading ${friendlySize(file.size)} directly to Cloudinary…`;
                uploaded = await sendUpload(
                    createPayload(file.slice(start, end, file.type), signature),
                    signature,
                    {
                        headers: {
                            "Content-Range": `bytes ${start}-${end - 1}/${file.size}`,
                            "X-Unique-Upload-Id": uploadId,
                        },
                        onProgress: (chunkProgress) => {
                            setProgress((start + chunkProgress * (end - start)) / file.size);
                        },
                    },
                );
            }
            return uploaded;
        }

        async function upload(file) {
            const extension = `.${file.name.split(".").pop().toLowerCase()}`;
            if (!VIDEO_EXTENSIONS.includes(extension)) {
                throw new Error("Choose an MP4 or WebM video.");
            }
            if (file.size > MAX_VIDEO_SIZE) {
                throw new Error("The video must be 250 MB or smaller.");
            }

            setProgress(0);
            status.textContent = "Preparing secure upload…";
            const signatureResponse = await fetch(signatureUrl, {
                method: "POST",
                credentials: "same-origin",
                headers: { "X-CSRFToken": csrfToken(), "Accept": "application/json" },
            });
            const signature = await signatureResponse.json();
            if (!signatureResponse.ok) throw new Error(signature.error || "Could not start the upload.");

            status.textContent = `Uploading ${friendlySize(file.size)} directly to Cloudinary…`;
            const uploaded = file.size > 100 * 1024 * 1024
                ? await uploadInChunks(file, signature)
                : await sendUpload(createPayload(file, signature), signature, {
                    onProgress: setProgress,
                });
            if (!uploaded.public_id) throw new Error("Cloudinary did not return a video reference.");

            target.value = uploaded.public_id;
            setProgress(1);
            status.textContent = `Uploaded ${friendlySize(file.size)}. Saving this project...`;
            remove.hidden = false;
        }

        picker.addEventListener("change", () => {
            const [file] = picker.files;
            if (!file) return;
            const extension = `.${file.name.split(".").pop().toLowerCase()}`;
            uploadedCurrentSelection = false;
            target.value = "";
            remove.hidden = true;
            setProgress(0, false);

            if (!VIDEO_EXTENSIONS.includes(extension)) {
                picker.value = "";
                status.textContent = "Choose an MP4 or WebM video.";
                return;
            }
            if (file.size > MAX_VIDEO_SIZE) {
                picker.value = "";
                status.textContent = "The video must be 250 MB or smaller.";
                return;
            }

            status.textContent = `${file.name} (${friendlySize(file.size)}) is ready. Click Save to upload and publish it.`;
        });

        remove.addEventListener("click", () => {
            target.value = "";
            picker.value = "";
            uploadedCurrentSelection = false;
            remove.hidden = true;
            setProgress(0, false);
            status.textContent = "The video will be removed when you save this project.";
        });

        category?.addEventListener("change", updateVideoStatus);
        form?.addEventListener("submit", async (event) => {
            if (uploadInProgress) {
                event.preventDefault();
                status.textContent = "The video is uploading. This project will save automatically when it is complete.";
                return;
            }

            const [selectedFile] = picker.files;
            if (selectedFile && !uploadedCurrentSelection) {
                event.preventDefault();
                pendingSubmitter = event.submitter;
                uploadInProgress = true;
                picker.disabled = true;
                try {
                    await upload(selectedFile);
                    uploadedCurrentSelection = true;
                    uploadInProgress = false;
                    picker.disabled = false;
                    form.requestSubmit(pendingSubmitter || undefined);
                } catch (error) {
                    target.value = "";
                    uploadedCurrentSelection = false;
                    setProgress(0, false);
                    status.textContent = error.message || "The upload failed. Please try saving again.";
                } finally {
                    uploadInProgress = false;
                    picker.disabled = false;
                }
                return;
            }

            if (category?.value === "video-editing" && !target.value) {
                event.preventDefault();
                status.textContent = "Choose a video before saving this video project.";
            }
        });
        updateVideoStatus();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initialiseDirectVideoUpload, { once: true });
    } else {
        initialiseDirectVideoUpload();
    }
})();
