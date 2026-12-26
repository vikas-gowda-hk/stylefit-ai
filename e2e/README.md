# End-to-end tests

A real browser uses the real site, API and database: a shopper registers, filters, orders and sees a declined payment, someone tries clothes on, and an admin manages products and orders.

```bash
pip install pytest playwright pillow fastapi uvicorn python-multipart
playwright install chromium
```

1. Set up the project and seed it, as the main README describes.
2. Start the API. To test the full try-on flow, first set `TRYON_PROVIDER=self_hosted`, `INFERENCE_SERVICE_URL=http://localhost:8100` and `INFERENCE_SERVICE_TOKEN=e2e-token`, and start the stand-in with `uvicorn stub_inference:app --port 8100`. Without it, the test checks the "not configured" state instead.
3. Build and start the site: `npm run build && npm run preview -- --port 5173` in `frontend`.
4. Run the tests with the admin account you created:

```bash
ADMIN_EMAIL=... ADMIN_PASSWORD=... python -m pytest
```

`stub_inference.py` is not an AI model. It stamps every image with "TEST STUB, NOT AN AI RESULT".
