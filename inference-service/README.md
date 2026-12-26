# Inference service

One HTTP endpoint around [FASHN VTON v1.5](https://github.com/fashn-AI/fashn-vton-1.5), for a machine with an NVIDIA GPU. The main backend calls it when `TRYON_PROVIDER=self_hosted`.

**Tested:** the HTTP contract, with a stub in place of the model. **Not tested here:** the Docker build and real inference, because the build environment had no GPU.

## Licences

The model code and weights are Apache-2.0, as are DWPose and YOLOX. The bundled `fashn-human-parser` inherits the [NVIDIA SegFormer licence](https://github.com/NVlabs/SegFormer/blob/master/LICENSE), which limits commercial use. Read it before you use this service in a business.

## Run it

You need an NVIDIA GPU (RTX 30 series or newer runs in the faster bf16 mode), the NVIDIA driver, Docker and the NVIDIA Container Toolkit. The first start downloads about 2 GB of weights to the volume.

```bash
docker build -t stylefit-inference .
docker run -d --gpus all -p 8100:8100 -v stylefit-weights:/weights \
  -e INFERENCE_SERVICE_TOKEN=a-long-random-value stylefit-inference
curl http://localhost:8100/health
```

GPU rental services that run containers, such as RunPod, Vast.ai, Modal or a cloud GPU virtual machine, all work. Put HTTPS in front of the service, keep the token secret and stop the machine when you are not using it, because GPUs are billed by the hour.

## Endpoint

`POST /v1/try-on` with `Authorization: Bearer <token>` and multipart fields:

| Field | Value |
|---|---|
| `person` | JPEG, PNG or WebP |
| `garment` | JPEG, PNG or WebP |
| `area` | `upper_body`, `lower_body` or `full_body` |
| `garment_photo_type` | `flat-lay` (default) or `model` |
| `steps` | 10 to 50, default 30. More is slower and finer |
| `seed` | Default 42 |

It returns a JPEG. Jobs run one at a time, and nothing is written to disk.

## Tests

```bash
pip install fastapi python-multipart httpx Pillow pytest
python -m pytest
```
