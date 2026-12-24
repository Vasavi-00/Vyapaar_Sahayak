// Pluggable TTS abstraction.
// Uses browser SpeechSynthesis by default so a dedicated backend/cloud TTS
// provider can be swapped in later without changing UI components.

export const SPEECH_LOCALES = {
  en: "en-IN",
  hi: "hi-IN",
  te: "te-IN",
};

const LANGUAGE_LABELS = {
  en: "English",
  hi: "Hindi",
  te: "Telugu",
};

export function isTtsSupported() {
  return typeof window !== "undefined" && "speechSynthesis" in window;
}

export function findBestVoice(langCode) {
  if (!isTtsSupported()) return null;

  const voices = window.speechSynthesis.getVoices() || [];
  if (!voices.length) return null;

  const preferredLocale = (SPEECH_LOCALES[langCode] || "en-IN").toLowerCase();
  const baseLang = (langCode || "en").toLowerCase();

  return (
    voices.find((v) => v.lang.toLowerCase() === preferredLocale) ||
    voices.find((v) => v.lang.toLowerCase().startsWith(baseLang)) ||
    null
  );
}

export function stopSpeaking() {
  if (isTtsSupported()) {
    window.speechSynthesis.cancel();
  }
}

export function speakText(text, language = "en", callbacks = {}) {
  const { onStart, onEnd, onError, onWarning } = callbacks;

  if (!isTtsSupported()) {
    onWarning?.("Text-to-speech is not supported in this browser.");
    onEnd?.();
    return false;
  }

  const cleanText = String(text || "").trim();
  if (!cleanText) {
    onEnd?.();
    return false;
  }

  stopSpeaking();

  const utterance = new SpeechSynthesisUtterance(cleanText);
  const preferredLocale = SPEECH_LOCALES[language] || "en-IN";
  const matchedVoice = findBestVoice(language);

  if (matchedVoice) {
    utterance.voice = matchedVoice;
    utterance.lang = matchedVoice.lang;
    onWarning?.("");
  } else {
    utterance.lang = preferredLocale;
    if (language !== "en") {
      onWarning?.(
        `No ${LANGUAGE_LABELS[language] || language} voice is installed in this browser. Using a fallback voice.`
      );
    } else {
      onWarning?.("");
    }
  }

  utterance.rate = 0.98;
  utterance.pitch = 1;

  let finished = false;
  const finishOnce = (cb) => {
    if (finished) return;
    finished = true;
    cb?.();
  };

  utterance.onstart = () => onStart?.();
  utterance.onend = () => finishOnce(onEnd);
  utterance.onerror = (event) => finishOnce(() => onError?.(event));

  try {
    window.speechSynthesis.speak(utterance);
    return true;
  } catch (err) {
    finishOnce(() => onError?.(err));
    return false;
  }
}
