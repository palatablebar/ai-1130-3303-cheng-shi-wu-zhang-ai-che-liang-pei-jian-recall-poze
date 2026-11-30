# 城市无障碍车辆配件召回 · 业务规格

车队备件柜管理员提交升降踏板替换请求。按铭牌词和跨厂替代目录两路召回，核验安装孔距、承重和仓库可用件，再用秩融合输出。

最终输出为厂牌兼容配件双渠道补货单。决策状态以 `result.decision` 为准，`stages` 按计算顺序保留输入与结果摘要。

## 决策阶段

### `lift_request`

将铭牌做兼容归一，保留型号连字符，同时生成检索词和尺寸范围。

输入字段 `plate`（str）、`base_model`（str）、`requested_gap`（int）、`minimum_load`（int）、`radius`（int）。

可复算核对项 `lift_constraints.model`、`lift_constraints.tokens`。

### `plate_keywords`

铭牌路使用语料内加权词覆盖和型号断言，保存每项命中来源。

输入字段 `lift_constraints`（obj）、`spare_catalog`（rows）。

可复算核对项 `plate_hits.0.sku`、`plate_hits.0.exact`。

### `exchange_catalog`

在有效认证图上做有界最短路径召回，证书链只保留可追溯的最小路径。

输入字段 `edges`（rows）、`blocked_certificates`（words）、`lift_constraints`（obj）、`spare_catalog`（rows）。

可复算核对项 `exchange_hits.0.certificates`、`exchange_hits.1.distance`。

### `stock_eligibility`

每个召回项对照仓库存量、安装孔距与限制载荷。多个拒绝原因同时留档。

输入字段 `plate_hits`（rows）、`exchange_hits`（rows）、`lift_constraints`（obj）、`spare_catalog`（rows）。

可复算核对项 `available_spares`、`sku_rejections.RM-00`。

### `spares_merge`

按过滤后的原始各路排名做倒数融合，重复实体每路只计一次。

输入字段 `plate_hits`（rows）、`exchange_hits`（rows）、`available_spares`（obj）、`sku_rejections`（obj）、`limit`（int）。

可复算核对项 `decision`、`spares.0.sku`、`spares.1.sku`。

## 单据与核对

`rows` 是由对象组成的数组，`obj` 是键值对象，`words` 是字符串数组，`ints` 是整数数组。数值须有限。快照中的后续字段由前序模块派生。

单据时点使用业务输入约定的分钟或日序，具体单位见阶段规则。运行指纹以按键排序的 UTF-8 JSON 计算 SHA-256。相同单据与策略重跑生成同一指纹。

下游动作由 `result.handoff` 记录。业务状态与请求错误分别处理。字段缺失或无效返回 422。有效单据依据模块输出给出签发、冻结、转派或保留证据的结论。
