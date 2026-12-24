import { useCallback, useEffect, useRef, useState } from "react";
import {
  Keyboard,
  Mic,
  Pause,
  Play,
  Plus,
  Send,
  Square,
  Volume2,
  VolumeX,
} from "lucide-react";

import api from "../services/api";
import { isTtsSupported, speakText, stopSpeaking as cancelTts } from "../services/tts";
import "./VoiceAssistant.css";

const SPEECH_THRESHOLD = 0.025; // RMS amplitude threshold for speech onset
const SILENCE_DURATION_MS = 1600; // Auto-stop after 1.6s of silence post-speech
const NO_SPEECH_RESET_MS = 15000; // Reset quiet cycle without uploading noise
const MAX_RECORDING_MS = 45000; // Hard safety cap per utterance
const ECHO_GUARD_MS = 450; // Brief delay after TTS ends before reopening mic
const VAD_POLL_MS = 80;

const FATAL_ERROR_CODES = new Set([
  "insufficient_quota",
  "authentication_error",
  "configuration_error",
]);

function getExtensionForMimeType(mimeType = "") {
  const normalized = mimeType.toLowerCase();
  if (normalized.includes("ogg")) return "ogg";
  if (normalized.includes("mp4") || normalized.includes("m4a")) return "mp4";
  if (normalized.includes("wav")) return "wav";
  if (normalized.includes("mpeg") || normalized.includes("mp3")) return "mp3";
  if (normalized.includes("flac")) return "flac";
  return "webm";
}

function getBestMimeType() {
  if (!window.MediaRecorder?.isTypeSupported) return "";
  const candidates = [
    "audio/webm;codecs=opus",
    "audio/webm",
    "audio/ogg;codecs=opus",
    "audio/mp4",
  ];
  return candidates.find((c) => window.MediaRecorder.isTypeSupported(c)) || "";
}

function formatTime(isoString) {
  if (!isoString) return "";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function normalizeStatusClass(statusLabel) {
  return statusLabel.toLowerCase().replace(/\s+/g, "-");
}

export default function VoiceAssistant({
  initialConversationId = null,
  onConversationChange = null,
}) {
  const [mode, setMode] = useState("voice"); // "voice" | "text"
  const [language, setLanguage] = useState("en");
  const [conversationId, setConversationId] = useState(initialConversationId);
  const [conversationTitle, setConversationTitle] = useState("New Conversation");
  const [messages, setMessages] = useState([]);
  const [textInput, setTextInput] = useState("");
  const [autoSpeakInTextMode, setAutoSpeakInTextMode] = useState(false);

  const [status, setStatus] = useState("Ready");
  const [sessionActive, setSessionActive] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [isBusy, setIsBusy] = useState(false);
  const [audioLevel, setAudioLevel] = useState(0);
  const [error, setError] = useState("");
  const [errorCode, setErrorCode] = useState("");
  const [voiceWarning, setVoiceWarning] = useState("");
  const [loadingConversation, setLoadingConversation] = useState(
    Boolean(initialConversationId)
  );

  // Refs for race-free voice loop management
  const mountedRef = useRef(true);
  const sessionActiveRef = useRef(false);
  const pausedRef = useRef(false);
  const speakingRef = useRef(false);
  const busyRef = useRef(false);
  const discardOnStopRef = useRef(false);
  const languageRef = useRef("en");
  const conversationIdRef = useRef(initialConversationId);
  const streamRef = useRef(null);
  const audioCtxRef = useRef(null);
  const analyserRef = useRef(null);
  const vadTimerRef = useRef(null);
  const restartTimerRef = useRef(null);
  const recorderRef = useRef(null);
  const chunksRef = useRef([]);
  const messagesEndRef = useRef(null);
  const beginListeningRef = useRef(null);

  useEffect(() => {
    languageRef.current = language;
  }, [language]);

  useEffect(() => {
    conversationIdRef.current = conversationId;
  }, [conversationId]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isBusy]);

  const clearTimers = useCallback(() => {
    if (vadTimerRef.current) {
      clearInterval(vadTimerRef.current);
      vadTimerRef.current = null;
    }
    if (restartTimerRef.current) {
      clearTimeout(restartTimerRef.current);
      restartTimerRef.current = null;
    }
  }, []);

  const stopRecorderOnly = useCallback((discard = true) => {
    discardOnStopRef.current = discard;
    if (vadTimerRef.current) {
      clearInterval(vadTimerRef.current);
      vadTimerRef.current = null;
    }
    const recorder = recorderRef.current;
    if (recorder && recorder.state === "recording") {
      try {
        recorder.stop();
      } catch {
        // Ignore already-stopped recorder
      }
    }
    setAudioLevel(0);
  }, []);

  const releaseMediaResources = useCallback(() => {
    clearTimers();
    stopRecorderOnly(true);

    if (audioCtxRef.current) {
      audioCtxRef.current.close().catch(() => {});
      audioCtxRef.current = null;
      analyserRef.current = null;
    }

    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
  }, [clearTimers, stopRecorderOnly]);

  const endVoiceSession = useCallback(
    (nextStatus = "Ready") => {
      sessionActiveRef.current = false;
      pausedRef.current = false;
      speakingRef.current = false;
      setSessionActive(false);
      setIsPaused(false);
      cancelTts();
      releaseMediaResources();
      if (mountedRef.current) {
        setStatus(nextStatus);
      }
    },
    [releaseMediaResources]
  );

  // Load initial conversation once on mount if provided
  useEffect(() => {
    if (!initialConversationId) return;
    if (initialConversationId === conversationIdRef.current && messages.length > 0) return;

    let active = true;
    api
      .get(`assistant/conversations/${initialConversationId}/`)
      .then((res) => {
        if (!active) return;
        setConversationId(res.data.id);
        setConversationTitle(res.data.title || "Conversation");
        setLanguage(res.data.language || "en");
        setMessages(
          (res.data.messages || []).map((m) => ({
            id: m.id,
            role: m.role,
            text: m.content,
            source: m.source,
            language: m.language,
            createdAt: m.created_at,
          }))
        );
      })
      .catch((err) => {
        if (!active) return;
        setError(
          err.response?.data?.error || "Unable to load that conversation."
        );
      })
      .finally(() => {
        if (active) setLoadingConversation(false);
      });

    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      sessionActiveRef.current = false;
      pausedRef.current = false;
      speakingRef.current = false;
      discardOnStopRef.current = true;
      cancelTts();
      clearTimers();
      if (recorderRef.current?.state === "recording") {
        try {
          recorderRef.current.stop();
        } catch {
          // Ignore unmount stop errors
        }
      }
      if (audioCtxRef.current) {
        audioCtxRef.current.close().catch(() => {});
      }
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
      }
    };
  }, [clearTimers]);

  const scheduleNextListen = useCallback((delayMs = ECHO_GUARD_MS) => {
    if (restartTimerRef.current) {
      clearTimeout(restartTimerRef.current);
    }
    restartTimerRef.current = setTimeout(() => {
      if (
        mountedRef.current &&
        sessionActiveRef.current &&
        !pausedRef.current &&
        !speakingRef.current &&
        !busyRef.current
      ) {
        beginListeningRef.current?.();
      }
    }, delayMs);
  }, []);

  const speakAndResume = useCallback(
    (text, lang, shouldAutoResume) => {
      speakingRef.current = true;
      setStatus("Speaking");

      speakText(text, lang, {
        onStart: () => {
          if (mountedRef.current) setStatus("Speaking");
        },
        onWarning: (msg) => {
          if (mountedRef.current) setVoiceWarning(msg);
        },
        onEnd: () => {
          speakingRef.current = false;
          if (!mountedRef.current) return;
          if (shouldAutoResume && sessionActiveRef.current && !pausedRef.current) {
            setStatus("Listening");
            scheduleNextListen(ECHO_GUARD_MS);
          } else if (pausedRef.current) {
            setStatus("Paused");
          } else {
            setStatus("Ready");
          }
        },
        onError: () => {
          speakingRef.current = false;
          if (!mountedRef.current) return;
          if (shouldAutoResume && sessionActiveRef.current && !pausedRef.current) {
            setStatus("Listening");
            scheduleNextListen(ECHO_GUARD_MS);
          } else {
            setStatus("Ready");
          }
        },
      });
    },
    [scheduleNextListen]
  );

  const sendMessageToAI = useCallback(
    async (text, source) => {
      const cleaned = String(text || "").trim();
      if (!cleaned) return false;

      const activeLang = languageRef.current;
      const optimisticId = `tmp-user-${Date.now()}`;

      setMessages((prev) => [
        ...prev,
        {
          id: optimisticId,
          role: "user",
          text: cleaned,
          source,
          language: activeLang,
          createdAt: new Date().toISOString(),
        },
      ]);

      if (mountedRef.current) {
        setStatus("Thinking");
      }

      const payload = {
        message: cleaned,
        language: activeLang,
        source,
      };
      if (conversationIdRef.current) {
        payload.conversation_id = conversationIdRef.current;
      }

      try {
        const chatResponse = await api.post("assistant/chat/", payload);
        if (!mountedRef.current) return false;

        const data = chatResponse.data;
        setConversationId(data.conversation_id);
        setConversationTitle(data.conversation_title || "Conversation");
        onConversationChange?.(data.conversation_id);

        if (data.safety_warning) {
          setVoiceWarning(data.safety_warning);
        }

        setMessages((prev) => [
          ...prev.map((m) =>
            m.id === optimisticId && data.user_message
              ? {
                  id: data.user_message.id,
                  role: "user",
                  text: data.user_message.content,
                  source: data.user_message.source,
                  language: data.user_message.language,
                  createdAt: data.user_message.created_at,
                }
              : m
          ),
          {
            id: data.assistant_message?.id || `tmp-asst-${Date.now()}`,
            role: "assistant",
            text: data.answer,
            source,
            language: activeLang,
            createdAt:
              data.assistant_message?.created_at || new Date().toISOString(),
          },
        ]);

        const shouldSpeak = source === "voice" || autoSpeakInTextMode;
        if (shouldSpeak && isTtsSupported()) {
          speakAndResume(data.answer, activeLang, source === "voice");
        } else if (source === "voice" && sessionActiveRef.current && !pausedRef.current) {
          scheduleNextListen(ECHO_GUARD_MS);
        } else {
          setStatus(pausedRef.current ? "Paused" : "Ready");
        }

        return true;
      } catch (err) {
        // Remove optimistic user message since backend did not persist it
        setMessages((prev) => prev.filter((m) => m.id !== optimisticId));
        throw err;
      }
    },
    [autoSpeakInTextMode, onConversationChange, scheduleNextListen, speakAndResume]
  );

  const handleApiError = useCallback(
    (err, fallbackMsg) => {
      if (!mountedRef.current) return;
      const msg = err.response?.data?.error || err.message || fallbackMsg;
      const code = err.response?.data?.code || "";
      const httpStatus = err.response?.status;

      setError(msg);
      setErrorCode(code);

      const isFatal =
        FATAL_ERROR_CODES.has(code) ||
        httpStatus === 401 ||
        httpStatus === 403 ||
        httpStatus === 429 ||
        httpStatus === 503;

      if (isFatal) {
        endVoiceSession("Error");
      } else {
        setStatus("Error");
      }
    },
    [endVoiceSession]
  );

  const processRecording = useCallback(
    async (audioBlob, mimeType) => {
      if (!mountedRef.current || !sessionActiveRef.current || pausedRef.current) {
        return;
      }

      if (!audioBlob || audioBlob.size < 256) {
        scheduleNextListen(250);
        return;
      }

      busyRef.current = true;
      setIsBusy(true);
      setError("");
      setErrorCode("");
      setStatus("Processing audio");

      try {
        const extension = getExtensionForMimeType(mimeType);
        const audioFile = new File([audioBlob], `recording.${extension}`, {
          type: mimeType || `audio/${extension}`,
        });

        const formData = new FormData();
        formData.append("audio", audioFile);
        formData.append("language", languageRef.current);

        setStatus("Transcribing");
        const transcriptionResponse = await api.post(
          "assistant/transcribe/",
          formData
        );

        if (!mountedRef.current) return;

        const transcript = transcriptionResponse.data.text?.trim();
        if (!transcript) {
          // Quiet / unintelligible clip — resume listening cleanly without error
          busyRef.current = false;
          setIsBusy(false);
          if (sessionActiveRef.current && !pausedRef.current) {
            setStatus("Listening");
            scheduleNextListen(300);
          } else {
            setStatus("Ready");
          }
          return;
        }

        await sendMessageToAI(transcript, "voice");
      } catch (err) {
        console.error("Voice assistant error:", err);
        handleApiError(err, "Unable to process your voice. Please try again.");
      } finally {
        busyRef.current = false;
        if (mountedRef.current) {
          setIsBusy(false);
        }
      }
    },
    [handleApiError, scheduleNextListen, sendMessageToAI]
  );

  const ensureAudioStream = useCallback(async () => {
    if (
      streamRef.current &&
      streamRef.current.getTracks().some((t) => t.readyState === "live")
    ) {
      return streamRef.current;
    }

    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      throw new Error(
        "Your browser does not support audio recording. Please use Chrome, Edge, or Firefox."
      );
    }

    const stream = await navigator.mediaDevices.getUserMedia({
      audio: {
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true,
      },
    });
    streamRef.current = stream;

    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (AudioCtx) {
      const ctx = new AudioCtx();
      const source = ctx.createMediaStreamSource(stream);
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 1024;
      analyser.smoothingTimeConstant = 0.25;
      source.connect(analyser);
      audioCtxRef.current = ctx;
      analyserRef.current = analyser;
    }

    return stream;
  }, []);

  const beginListeningCycle = useCallback(async () => {
    if (
      !mountedRef.current ||
      !sessionActiveRef.current ||
      pausedRef.current ||
      speakingRef.current ||
      busyRef.current
    ) {
      return;
    }

    try {
      const stream = await ensureAudioStream();
      if (
        !mountedRef.current ||
        !sessionActiveRef.current ||
        pausedRef.current ||
        speakingRef.current
      ) {
        return;
      }

      if (audioCtxRef.current?.state === "suspended") {
        await audioCtxRef.current.resume().catch(() => {});
      }

      chunksRef.current = [];
      discardOnStopRef.current = false;

      const mimeType = getBestMimeType();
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
        const wasDiscarded = discardOnStopRef.current;
        const finalMimeType = recorder.mimeType || mimeType || "audio/webm";
        const blob = new Blob(chunksRef.current, { type: finalMimeType });
        chunksRef.current = [];
        setAudioLevel(0);

        if (wasDiscarded || !mountedRef.current || !sessionActiveRef.current || pausedRef.current) {
          return;
        }

        processRecording(blob, finalMimeType);
      };

      recorder.start(250);
      setStatus("Listening");

      const startedAt = Date.now();
      let hasSpeech = false;
      let lastSpeechAt = startedAt;
      const analyser = analyserRef.current;
      const dataArray = analyser ? new Uint8Array(analyser.fftSize) : null;

      if (vadTimerRef.current) clearInterval(vadTimerRef.current);

      vadTimerRef.current = setInterval(() => {
        if (
          !mountedRef.current ||
          !sessionActiveRef.current ||
          pausedRef.current ||
          recorder.state !== "recording"
        ) {
          clearInterval(vadTimerRef.current);
          vadTimerRef.current = null;
          return;
        }

        const now = Date.now();
        let rms = 0;

        if (analyser && dataArray) {
          analyser.getByteTimeDomainData(dataArray);
          let sumSquares = 0;
          for (let i = 0; i < dataArray.length; i += 1) {
            const sample = (dataArray[i] - 128) / 128;
            sumSquares += sample * sample;
          }
          rms = Math.sqrt(sumSquares / dataArray.length);
          setAudioLevel(Math.min(100, Math.round(rms * 420)));
        }

        if (rms >= SPEECH_THRESHOLD) {
          if (!hasSpeech) {
            hasSpeech = true;
            setStatus("Recording");
          }
          lastSpeechAt = now;
        }

        if (hasSpeech && now - lastSpeechAt >= SILENCE_DURATION_MS) {
          stopRecorderOnly(false);
        } else if (hasSpeech && now - startedAt >= MAX_RECORDING_MS) {
          stopRecorderOnly(false);
        } else if (!hasSpeech && now - startedAt >= NO_SPEECH_RESET_MS) {
          // Discard quiet segment and restart listening cleanly
          stopRecorderOnly(true);
          scheduleNextListen(200);
        }
      }, VAD_POLL_MS);
    } catch (err) {
      console.error("Microphone error:", err);
      setError(
        err.name === "NotAllowedError"
          ? "Microphone permission was denied. Allow access in your browser settings and try again."
          : err.message || "Could not access your microphone."
      );
      setErrorCode("mic_error");
      endVoiceSession("Error");
    }
  }, [endVoiceSession, ensureAudioStream, processRecording, scheduleNextListen, stopRecorderOnly]);

  useEffect(() => {
    beginListeningRef.current = beginListeningCycle;
  }, [beginListeningCycle]);

  const startConversation = async () => {
    setError("");
    setErrorCode("");
    setMode("voice");
    cancelTts();
    speakingRef.current = false;
    pausedRef.current = false;
    sessionActiveRef.current = true;
    setIsPaused(false);
    setSessionActive(true);
    await beginListeningCycle();
  };

  const stopConversation = () => {
    endVoiceSession("Ready");
  };

  const togglePause = () => {
    if (!sessionActiveRef.current) return;

    if (!pausedRef.current) {
      pausedRef.current = true;
      setIsPaused(true);
      clearTimers();
      stopRecorderOnly(true);
      cancelTts();
      speakingRef.current = false;
      setStatus("Paused");
    } else {
      pausedRef.current = false;
      setIsPaused(false);
      setStatus("Listening");
      beginListeningCycle();
    }
  };

  const handleStopSpeaking = () => {
    cancelTts();
    speakingRef.current = false;
    if (sessionActiveRef.current && !pausedRef.current) {
      setStatus("Listening");
      scheduleNextListen(300);
    } else if (pausedRef.current) {
      setStatus("Paused");
    } else {
      setStatus("Ready");
    }
  };

  const handleModeSwitch = (targetMode) => {
    if (targetMode === mode) return;
    if (targetMode === "text" && sessionActiveRef.current) {
      endVoiceSession("Ready");
    }
    setMode(targetMode);
    setError("");
    setErrorCode("");
  };

  const handleLanguageChange = (newLang) => {
    setLanguage(newLang);
    languageRef.current = newLang;
    setVoiceWarning("");
    cancelTts();
    speakingRef.current = false;

    if (conversationIdRef.current) {
      api
        .patch(`assistant/conversations/${conversationIdRef.current}/`, {
          language: newLang,
        })
        .catch(() => {});
    }
  };

  const handleNewConversation = () => {
    endVoiceSession("Ready");
    setConversationId(null);
    setConversationTitle("New Conversation");
    setMessages([]);
    setTextInput("");
    setError("");
    setErrorCode("");
    setVoiceWarning("");
    onConversationChange?.(null);
  };

  const handleTextSubmit = async (e) => {
    e.preventDefault();
    const trimmed = textInput.trim();
    if (!trimmed || busyRef.current) return;

    setTextInput("");
    setError("");
    setErrorCode("");
    busyRef.current = true;
    setIsBusy(true);

    try {
      await sendMessageToAI(trimmed, "text");
    } catch (err) {
      console.error("Text chat error:", err);
      setTextInput(trimmed);
      handleApiError(err, "Unable to get a response. Please try again.");
    } finally {
      busyRef.current = false;
      if (mountedRef.current) {
        setIsBusy(false);
      }
    }
  };

  const handleReplayMessage = (text, msgLang) => {
    speakText(text, msgLang || language, {
      onStart: () => {
        speakingRef.current = true;
        if (mountedRef.current) setStatus("Speaking");
      },
      onWarning: (w) => {
        if (mountedRef.current) setVoiceWarning(w);
      },
      onEnd: () => {
        speakingRef.current = false;
        if (mountedRef.current) {
          setStatus(
            pausedRef.current
              ? "Paused"
              : sessionActiveRef.current
              ? "Listening"
              : "Ready"
          );
        }
      },
    });
  };

  const statusClass = normalizeStatusClass(status);

  return (
    <div className="voice-assistant">
      <div className="voice-header">
        <div>
          <h2>Vyapaar Sahayak AI</h2>
          <p className="voice-subtitle">
            {conversationId ? conversationTitle : "Hands-free voice & text guidance for your MSME"}
          </p>
        </div>

        <div className="voice-header-actions">
          <span className={`voice-status status-${statusClass}`}>
            <span className="status-dot" />
            {status}
          </span>
        </div>
      </div>

      <div className="voice-toolbar">
        <div className="voice-mode-toggle" role="tablist" aria-label="Interaction mode">
          <button
            type="button"
            role="tab"
            aria-selected={mode === "voice"}
            className={mode === "voice" ? "active" : ""}
            onClick={() => handleModeSwitch("voice")}
          >
            <Mic size={15} /> Voice Mode
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={mode === "text"}
            className={mode === "text" ? "active" : ""}
            onClick={() => handleModeSwitch("text")}
          >
            <Keyboard size={15} /> Text Mode
          </button>
        </div>

        <div className="voice-language">
          <label htmlFor="voice-language">Language</label>
          <select
            id="voice-language"
            value={language}
            disabled={isBusy}
            onChange={(event) => handleLanguageChange(event.target.value)}
          >
            <option value="en">English</option>
            <option value="hi">Hindi (हिन्दी)</option>
            <option value="te">Telugu (తెలుగు)</option>
          </select>
        </div>

        <button
          type="button"
          className="voice-new-chat"
          onClick={handleNewConversation}
          title="Start a new conversation"
        >
          <Plus size={15} /> New Chat
        </button>
      </div>

      <div className="voice-chat-messages">
        {loadingConversation ? (
          <div className="voice-empty">
            <p>Loading conversation...</p>
          </div>
        ) : messages.length === 0 ? (
          <div className="voice-empty">
            <div className="voice-mic-circle" aria-hidden="true">
              <Mic size={30} />
            </div>
            <h3>How can I help your business today?</h3>
            <p>
              {mode === "voice"
                ? "Click Start Conversation and speak naturally in English, Hindi, or Telugu. I'll detect when you pause, answer aloud, and listen again automatically."
                : "Type your question about Udyam, GST, FSSAI, or Shops & Establishments registrations."}
            </p>
          </div>
        ) : (
          messages.map((message, index) => (
            <div
              key={message.id || index}
              className={`voice-message ${message.role}`}
            >
              <div className="voice-message-meta">
                <strong>
                  {message.role === "user" ? "You" : "Vyapaar Sahayak"}
                </strong>
                <span>
                  {message.source === "voice" ? "Voice" : "Text"}
                  {message.createdAt ? ` · ${formatTime(message.createdAt)}` : ""}
                </span>
              </div>
              <p>{message.text}</p>
              {message.role === "assistant" && (
                <button
                  type="button"
                  className="voice-replay-button"
                  onClick={() => handleReplayMessage(message.text, message.language)}
                >
                  <Volume2 size={14} /> Listen
                </button>
              )}
            </div>
          ))
        )}

        {isBusy && (
          <div className="voice-processing">
            {status === "Transcribing"
              ? "Transcribing your speech..."
              : status === "Processing audio"
              ? "Uploading audio..."
              : "Preparing guidance..."}
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {mode === "voice" && sessionActive && (
        <div className="voice-meter-row" aria-live="polite">
          <span className="voice-meter-label">
            {isPaused
              ? "Paused"
              : status === "Speaking"
              ? "AI speaking (mic muted)"
              : status === "Recording"
              ? "Capturing speech..."
              : status === "Listening"
              ? "Listening for speech..."
              : status}
          </span>
          <div className="voice-meter-track">
            <div
              className={`voice-meter-fill ${status === "Recording" ? "recording" : ""}`}
              style={{ width: `${status === "Speaking" || isPaused ? 0 : audioLevel}%` }}
            />
          </div>
        </div>
      )}

      {voiceWarning && <div className="voice-warning">{voiceWarning}</div>}

      {error && (
        <div className="voice-error">
          <div>{error}</div>
          {errorCode && (
            <small className="voice-error-code">Error code: {errorCode}</small>
          )}
        </div>
      )}

      {mode === "voice" ? (
        <div className="voice-controls">
          {!sessionActive ? (
            <button
              type="button"
              className="voice-start-button"
              onClick={startConversation}
              disabled={isBusy}
            >
              <Mic size={16} /> Start Conversation
            </button>
          ) : (
            <>
              <button
                type="button"
                className="voice-stop-button"
                onClick={stopConversation}
              >
                <Square size={15} /> Stop Conversation
              </button>

              <button
                type="button"
                className="voice-secondary-button"
                onClick={togglePause}
              >
                {isPaused ? (
                  <>
                    <Play size={15} /> Resume Listening
                  </>
                ) : (
                  <>
                    <Pause size={15} /> Pause Listening
                  </>
                )}
              </button>
            </>
          )}

          <button
            type="button"
            className="voice-secondary-button"
            onClick={handleStopSpeaking}
          >
            <VolumeX size={15} /> Stop Speaking
          </button>
        </div>
      ) : (
        <form className="voice-text-form" onSubmit={handleTextSubmit}>
          <textarea
            rows={2}
            value={textInput}
            onChange={(e) => setTextInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                handleTextSubmit(e);
              }
            }}
            placeholder="Ask about Udyam, GST, FSSAI, documents, or eligibility..."
            disabled={isBusy}
            maxLength={4000}
          />
          <div className="voice-text-actions">
            <label className="voice-autospeak-toggle">
              <input
                type="checkbox"
                checked={autoSpeakInTextMode}
                onChange={(e) => setAutoSpeakInTextMode(e.target.checked)}
              />
              Read replies aloud
            </label>
            <div className="voice-text-buttons">
              <button
                type="button"
                className="voice-secondary-button"
                onClick={handleStopSpeaking}
              >
                <VolumeX size={15} /> Stop Speaking
              </button>
              <button
                type="submit"
                className="voice-start-button"
                disabled={isBusy || !textInput.trim()}
              >
                <Send size={15} /> Send
              </button>
            </div>
          </div>
        </form>
      )}
    </div>
  );
}
