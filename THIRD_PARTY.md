# Third-party software and services

This folder contains only the tool's own files. The Python packages below are not included: `install.ps1`
downloads them from PyPI into `.venv`, and each stays under its own licence. Licences are as reported by each
package's metadata in the working installation this distribution was made from (Python 3.12, December 2026).

## Python packages used directly by the program

| Package | Version | Licence | Used for |
|---|---|---|---|
| aiohttp | 3.14.5 | Apache-2.0 AND MIT | phone bridge web server |
| av (PyAV) | 19.0.2 | BSD-3-Clause; its Windows wheels bundle FFmpeg libraries (LGPL) | decoding the synthesized voice |
| edge-tts | 7.4.1 | LGPL-3.0-only AND MIT | free Microsoft online voice |
| faster-whisper | 1.2.1 | MIT | speech recognition |
| mcp | 1.30.0 | MIT | MCP server for Claude Code |
| numpy | 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | audio arrays, call window picture |
| sounddevice | 0.5.6 | MIT (bundles PortAudio, MIT) | microphone and speaker |
| webrtcvad-wheels | 2.0.14.post1 | MIT (wraps the WebRTC voice activity detector) | end-of-sentence detection |

## Python packages pulled in by those

| Package | Version | Licence |
|---|---|---|
| aiohappyeyeballs | 2.7.1 | PSF-2.0 |
| aiosignal | 1.4.0 | Apache-2.0 |
| annotated-types | 0.8.0 | MIT |
| anyio | 4.16.0 | MIT |
| attrs | 26.1.0 | MIT |
| certifi | 2026.11.20 | MPL-2.0 |
| cffi | 2.1.1 | MIT-0 |
| click | 8.5.1 | BSD-3-Clause |
| colorama | 0.4.6 | BSD |
| cryptography | 50.0.2 | Apache-2.0 OR BSD-3-Clause |
| ctranslate2 | 4.9.1 | MIT |
| filelock | 4.3.2 | MIT |
| flatbuffers | 25.12.19 | Apache-2.0 |
| frozenlist | 1.8.0 | Apache-2.0 |
| fsspec | 2026.9.0 | BSD-3-Clause |
| h11 | 0.16.0 | MIT |
| hf-xet | 1.8.0 | Apache-2.0 |
| httpcore | 1.0.9 | BSD-3-Clause |
| httpcore2 | 2.16.2 | BSD-3-Clause |
| httpx | 0.29.0 | BSD-3-Clause |
| httpx-sse | 0.4.3 | MIT |
| httpx2 | 2.16.2 | BSD-3-Clause |
| huggingface_hub | 2.5.0 | Apache-2.0 |
| idna | 3.20 | BSD-3-Clause |
| jsonschema | 4.26.0 | MIT |
| jsonschema-specifications | 2025.9.1 | MIT |
| mcp-types | 2.3.0 | MIT |
| multidict | 7.2.1 | Apache-2.0 |
| onnxruntime | 1.32.0 | MIT |
| opentelemetry-api | 1.45.2 | Apache-2.0 |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause |
| propcache | 0.5.4 | Apache-2.0 |
| protobuf | 7.36.2 | BSD-3-Clause |
| pycparser | 3.12 | BSD-3-Clause |
| pydantic | 2.14.4 | MIT |
| pydantic-settings | 2.16.3 | MIT |
| pydantic_core | 2.50.5 | MIT |
| PyJWT | 2.15.1 | MIT |
| python-dotenv | 1.2.4 | BSD-3-Clause |
| python-multipart | 0.0.34 | Apache-2.0 |
| pywin32 | 312 | PSF |
| PyYAML | 6.0.4 | MIT |
| referencing | 0.37.0 | MIT |
| rpds-py | 2026.9.1 | MIT |
| sse-starlette | 3.7.1 | BSD-3-Clause |
| starlette | 1.10.0 | BSD-3-Clause |
| tabulate | 0.10.0 | MIT |
| tokenizers | 0.23.3 | Apache-2.0 |
| tqdm | 4.70.1 | MPL-2.0 AND MIT |
| truststore | 0.10.5 | MIT |
| typing-inspection | 0.4.5 | MIT |
| typing_extensions | 4.16.0 | PSF-2.0 |
| uvicorn | 0.55.0 | BSD-3-Clause |
| yarl | 1.25.1 | Apache-2.0 |

`colorama` and `pywin32` are installed on Windows only (environment markers in requirements.txt). On Linux,
`sounddevice` uses the system's PortAudio library (MIT), which the user installs from the distribution.

## Only with an NVIDIA graphics card (requirements-gpu.txt, installed only if the user agrees; Windows and Linux)

| Package | Version | Licence |
|---|---|---|
| nvidia-cublas-cu12 | 12.9.2.10 | NVIDIA proprietary (LicenseRef-NVIDIA-Proprietary) |
| nvidia-cudnn-cu12 | 9.28.1.4 | NVIDIA proprietary (LicenseRef-NVIDIA-Proprietary) |
| nvidia-cuda-nvrtc-cu12 | 12.9.86 | NVIDIA proprietary |

These are not open source. Each user downloads them from PyPI under NVIDIA's own licence terms.

## Speech recognition models (downloaded at the first call, not included)

faster-whisper downloads the model named in `settings.json` from Hugging Face into the user's Hugging Face cache
(`%USERPROFILE%\.cache\huggingface\hub`): by default `large-v3-turbo` (GPU) or `small` (CPU). These are CTranslate2
conversions of OpenAI's Whisper models, which OpenAI released under the MIT licence; check the model page on
Hugging Face for the conversion's own licence statement.

## Separate products and services each user signs up for

The tool only connects to these; it does not include them, and every user needs their own account where one is
required:

- **Claude Code** and a **Claude subscription** (Anthropic) - the AI that does the work. Each user signs in with
  their own account; the tool is built to run on the subscription login only.
- **Microsoft online text-to-speech** - reached through the open-source library edge-tts, which uses the service
  behind Microsoft Edge's read-aloud feature. It is not an official Microsoft API and may change or stop working.
- **Typecast, OpenAI's speech API (or any server with the same request shape), ElevenLabs, or any other HTTP voice
  service** (optional) - only when the user chooses one in `settings.json` and enters their own API key; each is
  used under that service's own terms. The tool contains no code or data from these services, only requests in
  their published shape.
- **Tailscale** (optional, for phone calls) - private network between the user's phone and PC, under Tailscale's
  terms; each user uses their own tailnet.
- **Hugging Face** - hosts the speech recognition models downloaded at the first call.
- **Python** (python.org, PSF licence) - installed by the user.
