# 🌊 MoodSynth — Text-to-Audio Ambient Generator

A synthesis engine that uses a local LLM to translate human emotions and descriptions into real-time audio parameters.

## 🚀 The Concept: Parameter Space Mapping
This project mirrors a **Digital-to-Analog Converter (DAC)** but adds an AI layer at the front:
- **Input:** Natural language description (e.g., "dark forest", "peaceful rain").
- **LLM (The Translator):** Maps the mood to a specific parameter space (frequency, waveform, reverb, harmonics).
- **Synth Engine:** Converts these digital parameters into a NumPy signal and plays it through the speakers.

## 🛠 Tech Stack
- **Language:** Python 3.11+
- **AI Engine:** Ollama (Model: `qwen2.5:0.5b`) via local API requests.
- **Audio Processing:** `numpy` (signal generation), `sounddevice` (playback).
- **Synthesis:** Pure additive synthesis with harmonic layering and delay-line reverb.

## ✨ Key Features & Improvements
- ✅ **JSON Strict Mode:** Forced the LLM to output only valid JSON using Ollama's format constraints.
- ✅ **Custom Waveforms:** Added a `noise` generator (White Noise) specifically for ambient/weather effects.
- ✅ **Harmonic Layering:** Implemented a system that adds overtones based on the mood's "complexity" parameter.
- ✅ **Reverb Engine:** Created a simple but effective multi-tap delay line for spatial depth.
- ✅ **Optimized API:** Used direct HTTP requests to the Ollama server for low-latency sound generation.

## 📦 How to Run
1. Start Ollama: `ollama serve`
2. Pull the model: `ollama pull qwen2.5:0.5b`
3. Run the synth:
   ```bash
   python main.py
