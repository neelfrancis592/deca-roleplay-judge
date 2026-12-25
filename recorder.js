let mediaRecorder;
let recordedChunks = [];
let startTime = 0;
let timerInterval = null;
let secondsRemaining = 600; // 10 minutes
let recognition = null;

const preview = document.getElementById("preview");
const playback = document.getElementById("playback");
const startBtn = document.getElementById("start-btn");
const stopBtn = document.getElementById("stop-btn");
const timerDisplay = document.getElementById("timer-display");
const statusText = document.getElementById("status-text");
const transcriptBox = document.getElementById("transcript");
const durationInput = document.getElementById("duration-seconds");
const videoInput = document.getElementById("video-input");

function formatTime(sec) {
    const m = Math.floor(sec / 60).toString().padStart(2, "0");
    const s = (sec % 60).toString().padStart(2, "0");
    return `${m}:${s}`;
}

startBtn.addEventListener("click", async () => {
    recordedChunks = [];
    secondsRemaining = 600;
    timerDisplay.textContent = formatTime(secondsRemaining);
    playback.classList.add("d-none");

    try {
        const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
        preview.srcObject = stream;
        mediaRecorder = new MediaRecorder(stream);

        mediaRecorder.ondataavailable = (e) => {
            if (e.data.size > 0) recordedChunks.push(e.data);
        };

        mediaRecorder.onstop = () => {
            const blob = new Blob(recordedChunks, { type: "video/webm" });
            playback.src = URL.createObjectURL(blob);
            playback.classList.remove("d-none");

            // Attach recorded blob to hidden file input so the form can submit it
            const file = new File([blob], "roleplay.webm", { type: "video/webm" });
            const dt = new DataTransfer();
            dt.items.add(file);
            videoInput.files = dt.files;

            stream.getTracks().forEach((t) => t.stop());
        };

        mediaRecorder.start();
        startTime = Date.now();
        startBtn.disabled = true;
        stopBtn.disabled = false;
        statusText.textContent = "Recording in progress...";

        // Optional live browser speech-to-text (Chrome/Edge)
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (SpeechRecognition) {
            recognition = new SpeechRecognition();
            recognition.continuous = true;
            recognition.interimResults = false;
            recognition.lang = "en-US";
            recognition.onresult = (event) => {
                for (let i = event.resultIndex; i < event.results.length; i++) {
                    if (event.results[i].isFinal) {
                        transcriptBox.value += event.results[i][0].transcript + " ";
                    }
                }
            };
            recognition.start();
        }

        timerInterval = setInterval(() => {
            secondsRemaining--;
            timerDisplay.textContent = formatTime(Math.max(0, secondsRemaining));
            if (secondsRemaining <= 0) {
                stopBtn.click();
            }
        }, 1000);
    } catch (err) {
        statusText.textContent = "Camera/mic permission denied or unavailable.";
    }
});

stopBtn.addEventListener("click", () => {
    if (timerInterval) clearInterval(timerInterval);
    if (recognition) {
        recognition.stop();
        recognition = null;
    }
    if (mediaRecorder && mediaRecorder.state !== "inactive") {
        mediaRecorder.stop();
    }
    const elapsed = Math.max(1, Math.round((Date.now() - startTime) / 1000));
    durationInput.value = elapsed;
    startBtn.disabled = false;
    stopBtn.disabled = true;
    statusText.textContent = `Stopped (${elapsed}s). Review your video/transcript and click Judge My Roleplay.`;
});
