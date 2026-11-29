import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="HireLens Camera Test")

st.title("HireLens Camera Test")

camera_html = """
<!DOCTYPE html>
<html>
<body style="font-family:Arial;">

<video id="video" autoplay playsinline muted
style="width:100%;max-width:700px;background:black;border-radius:12px;">
</video>

<br><br>

<button id="cameraBtn" style="padding:12px;background:#4F46E5;color:white;">
Enable Camera
</button>

<button id="recordBtn" style="padding:12px;background:red;color:white;">
Start Recording
</button>

<button id="stopBtn" style="padding:12px;background:#333;color:white;">
Stop Recording
</button>

<p id="status">Camera not started</p>

<script>
let stream = null;
let recorder = null;
let chunks = [];

const video = document.getElementById("video");
const status = document.getElementById("status");

document.getElementById("cameraBtn").addEventListener("click", async function() {
    try {
        status.innerText = "Requesting camera permission...";

        stream = await navigator.mediaDevices.getUserMedia({
            video: true,
            audio: true
        });

        video.srcObject = stream;
        status.innerText = "Camera and microphone enabled";

    } catch (error) {
        status.innerText = "ERROR: " + error.name + " - " + error.message;
    }
});

document.getElementById("recordBtn").addEventListener("click", function() {
    if (!stream) {
        status.innerText = "Please enable camera first";
        return;
    }

    chunks = [];

    recorder = new MediaRecorder(stream);

    recorder.ondataavailable = function(event) {
        if (event.data.size > 0) {
            chunks.push(event.data);
        }
    };

    recorder.onstop = function() {
        const blob = new Blob(chunks, {type: "video/webm"});
        const url = URL.createObjectURL(blob);

        const a = document.createElement("a");
        a.href = url;
        a.download = "hirelens_interview.webm";
        a.click();

        status.innerText = "Recording downloaded";
    };

    recorder.start();
    status.innerText = "Recording...";
});

document.getElementById("stopBtn").addEventListener("click", function() {
    if (recorder && recorder.state === "recording") {
        recorder.stop();
    }
});

</script>
</body>
</html>
"""

components.html(camera_html, height=600, scrolling=False)