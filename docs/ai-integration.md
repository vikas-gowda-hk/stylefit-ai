# AI virtual try-on

The shop runs without any AI provider. In that state the try-on page shows **"AI Virtual Try-On is not configured. Please configure the inference provider."** and never invents a result. There is no demo mode, because the repository has no genuine pre-generated results to show.

## Which model?

Checked in December 2026. Read the current terms before you rely on them.

| | FASHN API | IDM-VTON on Replicate | Self-hosted FASHN VTON v1.5 |
|---|---|---|---|
| `TRYON_PROVIDER` | `fashn` | `replicate_idm_vton` | `self_hosted` |
| Licence | Commercial service terms | CC BY-NC-SA 4.0: **non-commercial only** | Model is Apache-2.0. Its human-parser helper inherits the NVIDIA SegFormer licence, which limits commercial use |
| Good for | A real shop | A college project or research | Learning, full control of photos |
| Hardware | None | None (runs on an A100) | Your own NVIDIA GPU |
| Cost | Prepaid credits | About $0.024 a run | The GPU's hourly price |
| Setup | One key | One token and a licence confirmation | A GPU server |
| Photo leaves your servers | Yes | Yes | No |

IDM-VTON is a diffusion model that outputs 768 x 1024 images. It cannot run usefully on ordinary CPU hosting such as Render's free plan, which is why inference is always a separate service here.

**For an MCA demo, IDM-VTON on Replicate is the cheapest route.** Say in your report that its licence is non-commercial.

## Option A: FASHN API

1. Create an account at <https://fashn.ai>, buy credits and create an API key.
2. Set these on the backend and restart it:

```ini
TRYON_PROVIDER=fashn
FASHN_API_KEY=your-key
```

The backend calls `POST /v1/run` with `tryon-v1.6`, then polls `GET /v1/status/{id}`. It asks for the result inline (`return_base64`), so the picture is not placed on FASHN's CDN.

## Option B: IDM-VTON on Replicate

1. Create an account at <https://replicate.com>, add billing and create an API token.
2. Set these and restart:

```ini
TRYON_PROVIDER=replicate_idm_vton
REPLICATE_API_TOKEN=your-token
ACCEPT_NONCOMMERCIAL_LICENSE=true
```

Without the last line the provider stays off. The model version is pinned in `REPLICATE_IDM_VTON_VERSION`. A cold start can take a minute or more.

## Option C: your own GPU

`inference-service/` wraps FASHN VTON v1.5 in one authenticated endpoint. Its README has the full steps. In short:

```bash
docker build -t stylefit-inference inference-service
docker run --gpus all -p 8100:8100 -v stylefit-weights:/weights \
  -e INFERENCE_SERVICE_TOKEN=a-long-random-value stylefit-inference
```

```ini
TRYON_PROVIDER=self_hosted
INFERENCE_SERVICE_URL=https://your-gpu-host
INFERENCE_SERVICE_TOKEN=the-same-long-random-value
```

## Check that it works

1. `GET /api/tryon/status` should return `"configured": true`.
2. Create a preview with a clear, front-facing photo.
3. If it fails, the page shows a plain message and the backend log has the detail:

| Log code | Meaning |
|---|---|
| `provider_auth` | Wrong key or token |
| `provider_credits` | No credits left |
| `provider_busy` | Rate limited |
| `timeout` | Took longer than `TRYON_TIMEOUT_SECONDS` |
| `fashn_PoseError` | No clear body in the photo |
| `bad_response` | The answer was not a readable image |

## Photo checks before the GPU

OpenCV rejects very dark or overexposed photos and warns about blur and landscape framing, so bad photos cost nothing. An optional MediaPipe check also confirms that one person is present and that the needed body parts are visible:

```bash
pip install -r backend/requirements-pose.txt
curl -L -o pose_landmarker_lite.task https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task
```

Then set `POSE_MODEL_PATH` to that file. The rules are unit tested. The MediaPipe call itself has not been run, because the model file could not be downloaded in the build environment.

## Garment pictures

The sample catalogue uses drawings, so the shop has no third-party photos. Try-on models are trained on photographs and give better results with them. For a good demo, upload real product photos in the admin panel: flat-lay or on a model, plain background, at least 768 x 1024 pixels. The first image of a product is the one used. Sarees are hard for current models, so expect weaker results.

## Adding a provider

1. Create a class in `backend/app/ai/providers/` that extends `VirtualTryOnProvider` and implements `generate`.
2. Raise `ProviderNotConfiguredError` in the constructor when a setting is missing, and `ProviderError` for every expected failure.
3. Add it to `PROVIDERS` in `backend/app/ai/registry.py` and to the choices of `tryon_provider` in `core/config.py`.
4. Test it with a scripted transport, as in `tests/test_providers.py`.

## Sources

- IDM-VTON code and licence: <https://github.com/yisol/IDM-VTON>
- IDM-VTON on Replicate: <https://replicate.com/cuuupid/idm-vton>
- FASHN API reference: <https://docs.fashn.ai/api-reference/tryon-v1-6>
- FASHN VTON v1.5: <https://github.com/fashn-AI/fashn-vton-1.5>
- FASHN human parser licence: <https://github.com/fashn-AI/fashn-human-parser>
