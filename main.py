import subprocess
import json
import numpy as np
import sounddevice as sd
import sys
import re
import urllib.request
import time

# ============================================================
# CONFIGURATION
# ============================================================
MODEL = "qwen2.5:0.5b" 
SAMPLE_RATE = 44100
ERROR_CACHE = {} 

def check_ollama():
    """Проверка доступности Ollama без жесткой блокировки"""
    try:
        # Пробуем через API — это надежнее
        urllib.request.urlopen("http://localhost:11434/api/tags", timeout=2)
        return True
    except:
        print("⚠️ Warning: Ollama API not responding. Make sure 'Ollama' app is running.")
        return False

# Запускаем проверку, но не выходим при ошибке, чтобы дать шанс API
check_ollama()

# ============================================================
# TODO #1: System Prompt (JSON Focused)
# ============================================================
SYNTH_PROMPT_TEMPLATE = """Mood: {mood}
Return ONLY JSON. No explanation.
Example: {{"base_freq":220,"tempo":1.0,"waveform":"sine","reverb":0.5,"amplitude":0.2,"harmonics":2}}
JSON:"""

# ============================================================
# LLM LOGIC (API Based for Stability)
# ============================================================
def get_params_from_mood(mood):
    if mood in ERROR_CACHE: return ERROR_CACHE[mood]
    
    url = "http://localhost:11434/api/generate"
    prompt = SYNTH_PROMPT_TEMPLATE.format(mood=mood)
    data = json.dumps({
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "format": "json"
    }).encode("utf-8")

    try:
        req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=15) as response:
            res = json.loads(response.read().decode("utf-8"))
            params = json.loads(res['response'])
            
            safe = {
                "base_freq": int(np.clip(params.get("base_freq", 220), 80, 800)),
                "waveform": str(params.get("waveform", "sine")).lower().strip(),
                "reverb": float(np.clip(params.get("reverb", 0.3), 0.0, 1.0)),
                "amplitude": float(np.clip(params.get("amplitude", 0.2), 0.05, 0.4)),
                "harmonics": int(np.clip(params.get("harmonics", 1), 1, 5)),
            }
            if safe["waveform"] not in WAVEFORMS: safe["waveform"] = "sine"
            ERROR_CACHE[mood] = safe
            return safe
    except Exception as e:
        print(f"⚠️ API Error: {e}. Using safe defaults.")
        return {"base_freq": 220, "waveform": "sine", "reverb": 0.3, "amplitude": 0.2, "harmonics": 1}

# ============================================================
# TODO #2: SYNTH ENGINE (Waveforms & Effects)
# ============================================================
def gen_sine(freq, duration):
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    return np.sin(2 * np.pi * freq * t)

def gen_square(freq, duration):
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    return np.sign(np.sin(2 * np.pi * freq * t))

def gen_triangle(freq, duration):
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    return 2 * np.abs(2 * (t * freq - np.floor(t * freq + 0.5))) - 1

def gen_sawtooth(freq, duration):
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    return 2 * (t * freq - np.floor(t * freq + 0.5))

def gen_noise(freq, duration):
    """Effect: White noise for wind/rain"""
    return np.random.uniform(-1, 1, int(SAMPLE_RATE * duration))

WAVEFORMS = {
    "sine": gen_sine, "square": gen_square, "triangle": gen_triangle,
    "sawtooth": gen_sawtooth, "noise": gen_noise
}

def apply_reverb(signal, depth):
    if depth <= 0: return signal
    output = signal.copy()
    delays = [29, 47, 73, 109]
    for delay_ms, decay in zip(delays, [0.6, 0.5, 0.4, 0.3]):
        delay_samples = int(SAMPLE_RATE * delay_ms / 1000)
        if delay_samples >= len(signal): continue
        delayed = np.zeros_like(signal)
        delayed[delay_samples:] = signal[:-delay_samples] * decay * depth
        output += delayed
    max_val = np.max(np.abs(output))
    if max_val > 1.0: output /= max_val
    return output

def add_harmonics(signal, base_freq, num_harmonics, waveform_func, duration):
    if num_harmonics <= 1: return signal
    output = signal.copy()
    for h in range(2, num_harmonics + 1):
        harmonic_freq = base_freq * h
        if harmonic_freq > 8000: break
        output += waveform_func(harmonic_freq, duration) * (1.0 / h)
    return output

# ============================================================
# MAIN
# ============================================================
def main():
    print("\n--- 🌊 MOODSYNTH READY ---")
    print("Commands: 'dark forest', 'heavy rain', 'chill lo-fi', 'quit'")
    
    while True:
        mood = input("\nMood > ").strip()
        if mood.lower() == 'quit': break
        if not mood: continue

        print("⌛ Analyzing mood...", end="\r")
        params = get_params_from_mood(mood)
        
        print(f"✅ Result: {params['waveform'].upper()} | {params['base_freq']}Hz | Reverb: {params['reverb']}")
        
        duration = 5.0
        wave_func = WAVEFORMS[params['waveform']]
        
        signal = wave_func(params['base_freq'], duration)
        signal = add_harmonics(signal, params['base_freq'], params['harmonics'], wave_func, duration)
        signal = apply_reverb(signal, params['reverb'])
        signal *= params['amplitude']

        print(f"▶️ Playing mood sound...")
        sd.play(signal, SAMPLE_RATE)
        sd.wait()
        print("✓ Done")

if __name__ == "__main__":
    main()