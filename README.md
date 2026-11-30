> 本地环境准备见 [RUNNING.md](RUNNING.md)。当前执行环境不提供 Docker，不要先尝试 `docker compose`。

# 城市无障碍车辆配件召回

车队备件柜管理员用它处理升降踏板替换请求，取得厂牌兼容配件双渠道补货单。按铭牌词和跨厂替代目录两路召回，核验安装孔距、承重和仓库可用件，再用秩融合输出。

## 启动与演示

```bash
docker compose up -d --build --wait
docker compose exec -T app python -m van_parts.cli find-spares --summary
docker compose exec -T app python -m van_parts.cli find-spares --case exception --summary
docker compose exec -T app python -m van_parts.cli inspect lift_request
docker compose exec -T app pytest -q
```

- 接口文档 `http://127.0.0.1:18262/docs`


调用 `/api/scenarios/regular` 或 `/api/scenarios/exception` 取业务单据，将其中的 `values` 原样 POST 到 `/api/run`。单独执行阶段时，可在接口文档里查看阶段契约。

CLI 的 `--input` 支持 JSON 文件与标准输入 `-`。`--stop-at` 可以在任一阶段停算。可将完整输出保存到文件，再执行 `verify <决策单路径> --input <原单据路径>` 核对。

[业务规格](docs/SPEC.md)
