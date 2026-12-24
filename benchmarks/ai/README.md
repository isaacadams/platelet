# Platelet and pframes on AI tasks

A local vision model answered six questions about edits to a recorded Excalidraw drawing. Each trial started from two ordered screenshots selected from the same 42-frame recording. The model saw the full first screen and either a second full screen or an encoded update. It had to identify shapes, count boxes or locate a change. No browser actions were scored.

We ran [Platelet's standalone Blood encoder](https://github.com/isaacadams/platelet/tree/65f737b2db17912354803eed5bdd5bb94eac3240) against [pframes 0.2.0](https://pypi.org/project/pframes/0.2.0/) and unfiltered PNGs. Both encoders used exact changes and a packed atlas. pframes used zero peak and mean tolerances. All arms received identical RGB inputs resized with Lanczos before timing. The optional Platelet Python integration was excluded. Each encoder supplied its own compact description and images. The model got the same task instructions in every arm.

We added the larger run after seeing metadata overhead on small frames. These are two views of the same six questions. Neither resolution tests high-resolution click grounding or long-running sessions.

Each row totals all six attempts, including failures. Est. USD assumes a dedicated machine priced at **$0.20/hour**, a hypothetical rate. The model ran locally with **$0 in inference API fees**. We have no cloud invoice or power measurement. At a fixed hourly rate, the cost column scales directly with time. It provides no independent evidence of savings.

## 384 × 240

| Input | Passed | Follow-ups | Input tokens | Output tokens | Total tokens | Total seconds | Est. USD |
|---|---:|---:|---:|---:|---:|---:|---:|
| pframes | 3/6 | 0 | 1,773 | 23 | 1,796 | 46.96 | 0.00261 |
| Platelet | 2/6 | 0 | 1,806 | 44 | 1,850 | 46.14 | 0.00256 |
| Unfiltered | 3/6 | 0 | 1,661 | 20 | 1,681 | 49.89 | 0.00277 |

[Model replies, evidence and usage by attempt](small.jsonl)

## 768 × 480

| Input | Passed | Follow-ups | Input tokens | Output tokens | Total tokens | Total seconds | Est. USD |
|---|---:|---:|---:|---:|---:|---:|---:|
| pframes | 3/6 | 0 | 3,780 | 45 | 3,825 | 129.91 | 0.00722 |
| Platelet | 2/6 | 0 | 3,726 | 23 | 3,749 | 127.16 | 0.00706 |
| Unfiltered | 4/6 | 0 | 4,829 | 22 | 4,851 | 192.52 | 0.01070 |

[Model replies, evidence and usage by attempt](large.jsonl)

## How to interpret the numbers

- One observation per task and arm. Order was randomized and rotated in blocks of three so each arm went first, second and third twice. The same model ran requests sequentially, with temperature zero and prompt caching disabled. We excluded availability checks, pilot runs and model loading. The Linux VM was shared. Low-priority development checks overlapped part of the larger visual run. Wall time is noisy and small differences are inconclusive.
- Each prompt allowed one MORE request to receive the original evidence. Follow-ups include the full prior conversation, new evidence and final reply. The server reported total input and generated tokens. Those counts include images where present. We verified zero cached prompt tokens.
- The score accepts a leading A through D with optional explanation. An answer that echoed several option letters initially fooled the leading-letter parser. We corrected that rule for all arms and retained the original replies. A guessed answer has a one-in-four chance on choice tasks. Six questions cannot establish a general ranking.
- Time starts at evidence preparation and includes model calls, retries and verification where applicable. Common fixture setup and server startup are excluded. The compact mode with the lowest token count can still lose information. Compare accuracy before judging efficiency.

[Per-task CSV](results.csv) · [Harness](vision.py) · [Model client](model.py) · [Aggregation and checks](report.py)

## Reproduce

The host was Linux x86-64 on an Intel Xeon Platinum 8573C with a four-CPU quota. We used Python 3.12.14 and Blood 0.0.22 release builds. The Python driver keeps the pframes module loaded and starts Platelet for each frame. Both encoders begin each task with a fresh session.

Use [llama.cpp b13705](https://github.com/ggml-org/llama.cpp/releases/tag/b13705) and the two matching [Qwen3-VL-2B-Instruct GGUF files](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF/tree/52d6c8ffea26cc873ac5ad116f8631268d7eb503). Start the loopback server, let it warm up, and leave it running for the trials.

```sh
llama-server -m Qwen3VL-2B-Instruct-Q4_K_M.gguf --mmproj mmproj-Qwen3VL-2B-Instruct-Q8_0.gguf --host 127.0.0.1 --port 18755 -t 4 -np 1 -c 8192 --no-cache-prompt --cache-ram 0 --no-webui
```

Build from the project root with `blood build --release -o platelet`. In a separate terminal with a fresh Python environment run the following from this directory.

```sh
python3 -m pip install pframes==0.2.0 Pillow==13.0.0 numpy==2.3.5
python3 vision.py ../../platelet > small-new.jsonl
python3 vision.py ../../platelet --large > large-new.jsonl
python3 report.py large-new.jsonl --hourly 0.20
```

Hardware, library versions and floating-point differences can affect replies. Replace the hourly rate with your own cost assumption.
