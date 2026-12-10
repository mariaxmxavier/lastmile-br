# Third-Party Licenses

This repository includes OpenSpec-generated workflow files from the
`@fission-ai/openspec` CLI. The CLI is used to generate these files; it is not
an application dependency.

Before adding or distributing third-party material, verify its license and
record the following information here:

| Name | Version | Type | Source | License | Use and attribution |
| --- | --- | --- | --- | --- | --- |
| OpenSpec (`@fission-ai/openspec`) | 2.3.0 | CLI-generated workflow files | [npm package](https://www.npmjs.com/package/@fission-ai/openspec) and [source repository](https://github.com/Fission-AI/OpenSpec) | MIT | Project-local Codex and Claude skills and OpenSpec scaffold; copyright FISSION AI INC. |
| ReActV: Tool-Augmented Delivery Planning with Verification | WebSci Companion ’26 (2026) | Research paper (PDF) | [ACM Digital Library](https://doi.org/10.1145/3795513.3810458) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Joyjit Chatterjee, David Gamtenadze, Akash Marar, and Pushkal Agarwal; ACM. |
| Brazilian Delivery Center | v2 | Dataset source (original CSVs are git-ignored; used as input to derived synthetic artifacts) | [Kaggle dataset](https://www.kaggle.com/datasets/nosbielcs/brazilian-delivery-center) | Kaggle listing: “Data files © Original Authors” | Attribute to the original authors; this listing does not establish redistribution permission. |
| FastAPI | 0.166.0 | Assistant API runtime | [PyPI](https://pypi.org/project/fastapi/0.166.0/) | MIT | HTTP application framework. |
| Pydantic | 2.14.4 | Assistant API runtime | [PyPI](https://pypi.org/project/pydantic/2.14.4/) | MIT | Request and response validation. |
| LangChain | 1.5.3 | Assistant PII middleware | [PyPI](https://pypi.org/project/langchain/1.5.3/) | MIT | Public `PIIMiddleware` before-model and after-model state hooks. |
| LangGraph | 1.3.1 | Assistant workflow runtime | [PyPI](https://pypi.org/project/langgraph/1.3.1/) | MIT | Compiles the route-start and question workflows. |
| Uvicorn | 0.56.0 | Assistant API server | [PyPI](https://pypi.org/project/uvicorn/0.56.0/) | BSD-3-Clause | Runs the ASGI application. |
| HTTPX | 0.29.0 | Assistant API test client | [PyPI](https://pypi.org/project/httpx/0.29.0/) | BSD-3-Clause | Used by FastAPI's in-process `TestClient`. |
| Transformers (optional) | 5.27.0 | Local model runtime | [PyPI](https://pypi.org/project/transformers/5.27.0/) | Apache-2.0 | Loads locally cached Qwen3 tokenizer and model. |
| PyTorch (optional) | 2.15.0 | Local model runtime | [PyPI](https://pypi.org/project/torch/2.15.0/) | BSD-3-Clause | Tensor and local inference runtime; install a platform-appropriate wheel. |
| Qwen3-0.6B | model card revision is not pinned by this demo | Optional local model weights | [Hugging Face model card](https://huggingface.co/Qwen/Qwen3-0.6B) | Apache-2.0 | Developed by the Qwen team; used only for local fact selection when already cached. The adapter does not download weights. |

Include the applicable license text or a link to it when required. For datasets
and assets, also record any usage, redistribution, or attribution conditions.

## OpenSpec MIT License

```text
MIT License

Copyright (c) 2025 FISSION AI INC

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
