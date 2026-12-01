# 有声书续听推荐训练切片 · 业务规格

音频推荐数据工程师提交章节续听曝光日志。以曝光时刻回溯播放计数，隔离迟到事件和未满期样本，按听众隔离切分并校验快照。

最终输出为可追溯的续听训练分片。决策状态以 `result.decision` 为准，`stages` 按计算顺序保留输入与结果摘要。

## 决策阶段

### `chapter_impressions`

按首次曝光标识构建可见日志，明确记录重复、未来与冲突样本。

输入字段 `impressions`（rows）、`as_of`（int）。

可复算核对项 `exposure_rows.1.id`、`excluded_impressions`。

### `playhead_history`

按听众与作品回查播放快照，播放发生在曝光前且接收时间未晚于曝光。

输入字段 `exposure_rows`（rows）、`playheads`（rows）。

可复算核对项 `resume_features.0.prior_seconds`、`resume_features.1.prior_seconds`、`resume_features.2.prior_seconds`。

### `resume_outcomes`

用已截止的窗口回填续听标签，未满期显式标空，禁止把尾部误当负样本。

输入字段 `resume_features`（rows）、`resumes`（rows）、`window`（int）、`as_of`（int）。

可复算核对项 `labeled_resumes.0.label`、`labeled_resumes.1.label`、`labeled_resumes.2.label`。

### `listener_folds`

按听众稳定分桶，听众跨书的历史不能同时进入训练和验证，待标样本单独留存。

输入字段 `labeled_resumes`（rows）、`split_salt`（str）。

可复算核对项 `listener_partitions.pending.0.impression`。

### `shard_manifest`

检查满期样本数和两个分片听众交集，配置版本被纳入各分片散列。

输入字段 `listener_partitions`（obj）、`listener_buckets`（obj）、`required_mature`（int）、`feature_version`（str）。

可复算核对项 `decision`、`manifest.pending.rows`、`listener_count`。

## 单据与核对

`rows` 是由对象组成的数组，`obj` 是键值对象，`words` 是字符串数组，`ints` 是整数数组。数值须有限。快照中的后续字段由前序模块派生。

单据时点使用业务输入约定的分钟或日序，具体单位见阶段规则。运行指纹以按键排序的 UTF-8 JSON 计算 SHA-256。相同单据与策略重跑生成同一指纹。

下游动作由 `result.handoff` 记录。业务状态与请求错误分别处理。字段缺失或无效返回 422。有效单据依据模块输出给出签发、冻结、转派或保留证据的结论。
