> 本地环境准备见 [RUNNING.md](RUNNING.md)。当前执行环境不提供 Docker，不要先尝试 `docker compose`。

# 有声书续听推荐训练切片

音频推荐数据工程师用它处理章节续听曝光日志，取得可追溯的续听训练分片。以曝光时刻回溯播放计数，隔离迟到事件和未满期样本，按听众隔离切分并校验快照。

## 启动与演示

```bash
docker compose up -d --build --wait
docker compose exec -T app python -m listening_pit.cli cut-resume-shard --summary
docker compose exec -T app python -m listening_pit.cli cut-resume-shard --case exception --summary
docker compose exec -T app python -m listening_pit.cli inspect chapter_impressions
docker compose exec -T app pytest -q
```

- 接口文档 `http://127.0.0.1:18265/docs`


调用 `/api/scenarios/regular` 或 `/api/scenarios/exception` 取业务单据，将其中的 `values` 原样 POST 到 `/api/run`。单独执行阶段时，可在接口文档里查看阶段契约。

CLI 的 `--input` 支持 JSON 文件与标准输入 `-`。`--stop-at` 可以在任一阶段停算。可将完整输出保存到文件，再执行 `verify <决策单路径> --input <原单据路径>` 核对。

[业务规格](docs/SPEC.md)
