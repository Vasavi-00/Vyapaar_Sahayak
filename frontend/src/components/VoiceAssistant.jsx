
import { useEffect, useRef, useState } from "react";
import api from "../services/api";
import "./VoiceAssistant.css";

export default function VoiceAssistant() {
  const [language, setLanguage] = useState("en");
  const [messages, setMessages] = useState([]);
  const [status, setStatus] = useState("Ready");
  const [isRecording, setIsRecording] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [error, setError] = useState("");

  const recorderRef = useRef(null);
  const streamRef = useRef(null);
  const chunksRef = useRef([]);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;

    return () => {
      mountedRef.current = false;

      if (recorderRef.current?.state === "recording") {
        recorderRef.current.stop();
      }

      streamRef.current?.getTracks().forEach((track) => track.stop());

      if ("speechSynthesis" in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  const speak = (text) => {
    if (!("speechSynthesis" in window)) return;

    window.speechSynthesis.cancel();

    const utterance = new SpeechSynthesisUtterance(text);

    const speechLanguages = {
      en: "en-IN",
      hi: "hi-IN",
      te: "te-IN",
    };

    utterance.lang = speechLanguages[language] || "en-IN";
    utterance.rate = 1;

    utterance.onstart = () => {
      if (mountedRef.current) setStatus("Speaking");
    };

    utterance.onend = () => {
      if (mountedRef.current) setStatus("Ready");
    };

    utterance.onerror = () => {
      if (mountedRef.current) setStatus("Ready");
    };

    window.speechSynthesis.speak(utterance);
  };

  const processRecording = async (audioBlob, mimeType) => {
    if (!audioBlob || audioBlob.size === 0) {
      setError("No audio was recorded. Please try again.");
      setStatus("Ready");
      return;
    }

    setIsProcessing(true);
    setError("");
    setStatus("Transcribing your voice...");

    try {
      const extension = mimeType.includes("mp4") ? "mp4" : "webm";
      const audioFile = new File(
        [audioBlob],
        `recording.${extension}`,
        { type: mimeType || "audio/webm" }
      );

      const formData = new FormData();
      formData.append("audio", audioFile);
      formData.append("language", language);

      // Step 1: Convert the recording into text using OpenAI.
      const transcriptionResponse = await api.post(
        "assistant/transcribe/",
        formData
      );

      const transcript = transcriptionResponse.data.text?.trim();

      if (!transcript) {
        throw new Error(
          "No words were detected. Please speak clearly and try again."
        );
      }

      setMessages((previous) => [
        ...previous,
        { role: "user", text: transcript },
      ]);

      setStatus("Preparing your answer...");

      // Step 2: Send the transcript to the existing AI chat endpoint.
      const chatResponse = await api.post("assistant/chat/", {
        message: transcript,
        language,
      });

      const answer = chatResponse.data.answer;

      setMessages((previous) => [
        ...previous,
        { role: "assistant", text: answer },
      ]);

      setStatus("Speaking");
      speak(answer);
    } catch (err) {
      console.error("Voice assistant error:", err);

      const message =
        err.response?.data?.error ||
        err.message ||
        "Unable to process your voice. Please try again.";

      setError(message);
      setStatus("Ready");
    } finally {
      if (mountedRef.current) {
        setIsProcessing(false);
      }
    }
  };

  const startRecording = async () => {
    try {
      setError("");

      if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
        setError("Your browser does not support audio recording. Please use Chrome or Edge.");
        return;
      }

      const stream = await navigator.mediaDevices.getUserMedia({
        audio: true,
      });

      streamRef.current = stream;
      chunksRef.current = [];

      let mimeType = "";

      if (MediaRecorder.isTypeSupported("audio/webm;codecs=opus")) {
        mimeType = "audio/webm;codecs=opus";
      } else if (MediaRecorder.isTypeSupported("audio/webm")) {
        mimeType = "audio/webm";
      } else if (MediaRecorder.isTypeSupported("audio/mp4")) {
        mimeType = "audio/mp4";
      }

      const recorder = mimeType
        ? new MediaRecorder(stream, { mimeType })
        : new MediaRecorder(stream);

      recorderRef.current = recorder;

      recorder.ondataavailable = (event) => {
        if (event.data && event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      recorder.onstop = () => {
        const finalMimeType = recorder.mimeType || mimeType || "audio/webm";

        const audioBlob = new Blob(chunksRef.current, {
          type: finalMimeType,
        });

        chunksRef.current = [];

        stream.getTracks().forEach((track) => track.stop());
        streamRef.current = null;

        processRecording(audioBlob, finalMimeType);
      };

      recorder.start();

      setIsRecording(true);
      setStatus("Recording... Speak now.");
    } catch (err) {
      console.error("Microphone error:", err);

      setError(
        "Could not access your microphone. Allow microphone permission in your browser and try again."
      );

      setStatus("Ready");
    }
  };

  const stopRecording = () => {
    const recorder = recorderRef.current;

    if (recorder && recorder.state === "recording") {
      recorder.stop();
      setIsRecording(false);
      setStatus("Uploading recording...");
    }
  };

  const stopSpeaking = () => {
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }

    setStatus("Ready");
  };

  return (
    <div className="voice-assistant">
      <div className="voice-header">
        <div>
          <h2>Vyapaar Sahayak</h2>
          <p>Speak naturally. I'll help you understand business services.</p>
        </div>
        <span className="voice-status">{status}</span>
      </div>

      <div className="voice-language">
        <label htmlFor="voice-language">Conversation language</label>
        <select
          id="voice-language"
          value={language}
          disabled={isRecording || isProcessing}
          onChange={(event) => setLanguage(event.target.value)}
        >
          <option value="en">English</option>
          <option value="hi">Hindi</option>
          <option value="te">Telugu</option>
        </select>
      </div>

      <div className="voice-chat-messages">
        {messages.length === 0 && (
          <div className="voice-empty">
            <div className="voice-mic-icon">🎙️</div>
            <h3>How can I help your business?</h3>
            <p>
              Select your language, start recording, and ask your question.
              Stop recording when you finish speaking.
            </p>
          </div>
        )}

        {messages.map((message, index) => (
          <div
            key={index}
            className={`voice-message ${message.role}`}
          >
            <strong>
              {message.role === "user" ? "You" : "Vyapaar Sahayak"}
            </strong>
            <p>{message.text}</p>
          </div>
        ))}

        {isProcessing && (
          <div className="voice-processing">
            Processing your voice...
          </div>
        )}
      </div>

      {error && <div className="voice-error">{error}</div>}

      <div className="voice-controls">
        {!isRecording ? (
          <button
            type="button"
            className="voice-start-button"
            onClick={startRecording}
            disabled={isProcessing}
          >
            🎙️ Start Recording
          </button>
        ) : (
          <button
            type="button"
            className="voice-stop-button"
            onClick={stopRecording}
          >
            ⏹ Stop Recording
          </button>
        )}

        <button
          type="button"
          className="voice-secondary-button"
          onClick={stopSpeaking}
        >
          Stop Speaking
        </button>
      </div>
    </div>
  );
}
