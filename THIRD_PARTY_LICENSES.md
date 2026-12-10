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
| next (frontend runtime dependency) | 16.5.1 | npm, direct dependency | [npm package](https://www.npmjs.com/package/next) | MIT (not yet verified from `node_modules`) | Frontend mockup framework; copyright Vercel, Inc. |
| react (frontend runtime dependency) | 19.3.1 | npm, direct dependency | [npm package](https://www.npmjs.com/package/react) | MIT (not yet verified from `node_modules`) | Frontend UI library; copyright Meta Platforms, Inc. and affiliates. |
| react-dom (frontend runtime dependency) | 19.3.1 | npm, direct dependency | [npm package](https://www.npmjs.com/package/react-dom) | MIT (not yet verified from `node_modules`) | React DOM renderer; copyright Meta Platforms, Inc. and affiliates. |
| @redocly/cli (frontend dev dependency) | 2.89.0 | npm, direct dev dependency | [npm package](https://www.npmjs.com/package/@redocly/cli) | MIT (not yet verified from `node_modules`) | Lints the OpenAPI contracts (`lint:contracts`). |
| @testing-library/react (frontend dev dependency) | 16.3.3 | npm, direct dev dependency | [npm package](https://www.npmjs.com/package/@testing-library/react) | MIT (not yet verified from `node_modules`) | Component tests. |
| @types/node (frontend dev dependency) | 26.6.12 | npm, direct dev dependency | [npm package](https://www.npmjs.com/package/@types/node) | MIT (not yet verified from `node_modules`) | Node.js type definitions. |
| @types/react (frontend dev dependency) | 19.3.3 | npm, direct dev dependency | [npm package](https://www.npmjs.com/package/@types/react) | MIT (not yet verified from `node_modules`) | React type definitions. |
| ajv (frontend dev dependency) | 8.20.0 | npm, direct dev dependency | [npm package](https://www.npmjs.com/package/ajv) | MIT (not yet verified from `node_modules`) | JSON Schema validation of contract examples. |
| jsdom (frontend dev dependency) | 31.1.0 | npm, direct dev dependency | [npm package](https://www.npmjs.com/package/jsdom) | MIT (not yet verified from `node_modules`) | DOM environment for Vitest. |
| openapi-typescript (frontend dev dependency) | 7.13.0 | npm, direct dev dependency | [npm package](https://www.npmjs.com/package/openapi-typescript) | MIT (not yet verified from `node_modules`) | Generates TypeScript types from the contracts (`gen:api`). |
| typescript (frontend dev dependency) | 5.9.3 | npm, direct dev dependency | [npm package](https://www.npmjs.com/package/typescript) | Apache-2.0 (not yet verified from `node_modules`) | Type checker (`typecheck`). |
| vitest (frontend dev dependency) | 5.1.2 | npm, direct dev dependency | [npm package](https://www.npmjs.com/package/vitest) | MIT (not yet verified from `node_modules`) | Test runner. |
| yaml (frontend dev dependency) | 2.9.1 | npm, direct dev dependency | [npm package](https://www.npmjs.com/package/yaml) | ISC (not yet verified from `node_modules`) | YAML parsing for contract tooling. |
| fastapi (services dependency) | 0.124.4 | PyPI, pinned in `services/requirements.txt` | [PyPI package](https://pypi.org/project/fastapi/) | MIT (from installed package metadata) | HTTP framework of the simulated backend; copyright Sebastián Ramírez. |
| uvicorn (services dependency) | 0.38.0 | PyPI, pinned in `services/requirements.txt` | [PyPI package](https://pypi.org/project/uvicorn/) | BSD-3-Clause (from installed package metadata) | ASGI server that runs the simulated backend; copyright Tom Christie and contributors. |
| tinydb (services dependency) | 4.8.2 | PyPI, pinned in `services/requirements.txt` | [PyPI package](https://pypi.org/project/tinydb/) | MIT (from installed package metadata) | Document store for assistant conversations and delivery documents; copyright Markus Siemens. |
| pyyaml (services dependency) | 6.0.3 | PyPI, pinned in `services/requirements.txt` | [PyPI package](https://pypi.org/project/PyYAML/) | MIT (from installed package metadata) | Loads the OpenAPI contracts in the conformance tests; copyright Kirill Simonov and PyYAML contributors. |
| jsonschema (services dependency) | 4.25.1 | PyPI, pinned in `services/requirements.txt` | [PyPI package](https://pypi.org/project/jsonschema/) | MIT (from installed package metadata) | Validates responses against the contract schemas in the tests; copyright Julian Berman. |
| httpx (services dependency) | 0.28.1 | PyPI, pinned in `services/requirements.txt` | [PyPI package](https://pypi.org/project/httpx/) | BSD-3-Clause (from installed package metadata) | HTTP client used by the FastAPI test client; copyright Encode OSS Ltd. and Tom Christie. |
| pytest (services dependency) | 9.0.2 | PyPI, pinned in `services/requirements.txt` | [PyPI package](https://pypi.org/project/pytest/) | MIT (from installed package metadata) | Test runner for the services; copyright Holger Krekel and pytest contributors. |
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

## Magic UI iPhone frame

https://github.com/magicuidesign/magicui/blob/main/LICENSE.md

MIT License

Copyright (c) Magic UI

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


## Missions motorcycle photograph

Photograph from [Unsplash](https://images.unsplash.com/photo-1558981806-ec527fa84c39), used under the [Unsplash License](https://unsplash.com/license).
