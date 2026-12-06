# Third-party components

This project ships only its own code: the CLI, the hook and worker scripts, and the plugin files. It bundles no model weights and builds no image; the speech server is a ready-made image pulled from its publisher.

| Component | License | Source |
|---|---|---|
| Kokoro-FastAPI (image `ghcr.io/remsky/kokoro-fastapi-cpu`) | Apache-2.0 | https://github.com/remsky/Kokoro-FastAPI |
| Kokoro-82M model and voices, used by that server | Apache-2.0 | https://huggingface.co/hexgrad/Kokoro-82M |
| espeak-ng, inside that image | GPL-3.0 | https://github.com/espeak-ng/espeak-ng |

espeak-ng is installed in the Kokoro-FastAPI image from Debian packages. This project doesn't link, ship or change it.

## No warranty

This project, and your use of these components, is provided AS IS with NO WARRANTY. You are responsible for complying with each component's license. See [LICENSE](LICENSE).
