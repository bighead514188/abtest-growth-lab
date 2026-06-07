# ABTestLab — A/B 实验模拟平台

基于 FastAPI + Vue3 的全栈 A/B 实验模拟与分析平台，支持标准 AB 实验、AA 实验、用户日志回溯、自定义数据集实验等功能。

## 1. 技术栈

- **后端**：FastAPI + NumPy + SciPy + SQLAlchemy + PyMySQL
- **前端**：Vue3 + Vite + Axios + ECharts
- **存储**：MySQL `abtest_platform` 数据库

## 2. 已实现功能

### 实验类型
- **AB 实验**：标准对照组 vs 实验组，支持配置 CTR/CVR/时长基准值和实验提升比例
- **AA 实验**：两组均为对照组，用于验证分流系统的无偏性和检验第一类错误率
- **用户日志回溯**：利用历史日志模拟实验分组，适用于无法进行在线实验的场景

### 分流系统
- 基于 `user_id + experiment_id` 的 hash 稳定分流
- 支持多种哈希算法：MD5、SHA256、MurmurHash
- 支持单层分流和正交分层两种模式，同一用户流量可同时参与多个实验

### 用户模拟
- 用户属性：性别、设备、活跃度、新老用户
- 用户行为：曝光、点击、转化、停留时长、10秒退出、收入
- 支持大数据量模拟（十万级至百万级用户）

### 指标计算
- CTR、CVR、总转化率、人均停留时长、10秒退出率、ARPU
- 比率指标：双样本比例 Z 检验
- 均值指标：Welch T 检验
- SRM：卡方拟合优度检验
- 分层分析：按性别、设备、活跃度拆解主指标

### 统计增强
- **CUPED 方差缩减**：利用预实验协变量降低指标方差，提升检验灵敏度
- **多重检验校正**：Bonferroni 校正 + Benjamini-Hochberg FDR 控制
- **样本量估算**：支持估算所需样本量 / 反推 MDE / Power Analysis

### 实验运行周期
- 按天模拟实验，生成日级累积指标趋势
- ECharts 趋势图可视化，支持切换不同指标查看

### 触发分析
- 按用户属性/行为进行触发条件筛选
- 分析触发条件下指标变化

### 自定义实验
- 导入用户数据集（JSON / CSV / TXT）
- 自定义指标：支持 Python 或 SQL 模式编写指标计算逻辑
- 内置代码编辑器，连接本地 Python 解释器

### 报告导出
- 一键生成 HTML 实验报告，包含指标表、CUPED 结果、趋势数据、分层分析

### 审批流程
- 用户注册/登录（多角色：admin / reviewer / viewer）
- 实验审批流程：draft → pending → approved / rejected

### 前端展示
- 实验列表、实验详情、指标对比图、显著性结论、分层结果
- AB 实验知识体系（9 个模块，从基础概念到高级分析）
- 开屏动画

### API 安全
- Bearer Token 认证

## 3. 环境准备

### 3.1 初始化 MySQL 数据库

在 Navicat 或任意 MySQL 客户端中依次执行：

```bash
# 1. 创建数据库和基础表
mysql -u root -p < sql/init.sql

# 2. 更新 schema（AA实验、正交分层、多哈希算法、日级指标、用户表、审批状态）
mysql -u root -p < sql/update_schema.sql
```

或者直接复制 `sql/init.sql` 和 `sql/update_schema.sql` 中的 SQL 语句在客户端中执行。

### 3.2 配置数据库连接

编辑 `backend/app/config.py`，修改 MySQL 连接信息：

```python
DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "你的密码",
    "database": "abtest_platform",
}
```

也可通过环境变量设置：`MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`。

## 4. 运行方式

### 4.1 启动后端

```bash
cd backend
python -m venv .venv

# Windows PowerShell
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
python run.py
```

后端地址：`http://127.0.0.1:8000`
接口文档：`http://127.0.0.1:8000/docs`

### 4.2 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端地址：`http://127.0.0.1:5173`

## 5. 核心目录说明

```text
abtest_platform_base/
├── backend/
│   ├── run.py                     # 启动入口
│   ├── requirements.txt           # Python 依赖
│   └── app/
│       ├── main.py                # FastAPI 入口和所有接口
│       ├── config.py              # 数据库连接配置
│       ├── database.py            # SQLAlchemy 引擎和会话
│       ├── models.py              # ORM 模型（8张表）
│       ├── repository.py          # MySQL 存储层
│       ├── schemas.py             # 请求/响应数据结构
│       └── services/
│           ├── assignment.py      # hash 稳定分流 + 正交分层
│           ├── hash_algos.py      # 多哈希算法实现
│           ├── simulator.py       # 用户行为模拟 + 指标汇总
│           ├── daily_simulator.py # 日级实验模拟 + 趋势数据
│           ├── stats.py           # Z检验、T检验、SRM检测
│           ├── aa_simulator.py    # AA 实验模拟
│           ├── cuped.py           # CUPED 方差缩减
│           ├── multiple_testing.py # 多重检验校正
│           ├── sample_size.py     # 样本量估算
│           ├── report.py          # HTML 报告生成
│           ├── trigger_analysis.py # 触发分析
│           └── trigger_filter.py  # 触发条件筛选
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── App.vue                # 主页面（含样本量估算）
│       ├── main.js                # 入口
│       ├── style.css              # 页面样式
│       ├── api/client.js          # 后端 API 封装
│       └── components/
│           ├── ExperimentDetail.vue  # 实验详情（趋势图、报告导出）
│           ├── MetricChart.vue       # ECharts 指标图
│           ├── DailyTrendChart.vue   # 日级趋势图
│           ├── SampleSizeCalculator.vue # 样本量估算器
│           ├── CustomABTest.vue      # 自定义数据集实验
│           ├── ABTestKnowledge.vue   # AB 实验知识体系
│           └── SplashScreen.vue      # 开屏动画
└── sql/
    ├── init.sql                   # 数据库初始化脚本
    └── update_schema.sql          # Schema 更新脚本
```

## 6. 数据库表结构

| 表名 | 说明 |
|------|------|
| `experiments` | 实验元信息（含审批状态） |
| `assignment_log` | 分流记录 |
| `event_records` | 用户行为事件 |
| `aa_experiment_logs` | AA 实验运行日志 |
| `trigger_analysis` | 触发分析结果 |
| `imported_datasets` | 用户导入的数据集 |
| `daily_metrics` | 日级累积指标趋势 |
| `users` | 用户与角色管理 |

## 7. API 概览

| 模块 | 端点 | 说明 |
|------|------|------|
| 实验 CRUD | `/api/experiments` | 列表、创建、查看、更新、删除 |
| 分流 | `/api/assign`, `/api/multi-assign` | 单用户 / 批量分流 |
| 运行 | `/api/experiments/{id}/run` | 执行实验模拟 |
| 时间切片 | `/api/experiments/{id}/timeslice` | 按时间切片查看指标趋势 |
| 日级趋势 | `/api/experiments/{id}/daily-trend` | 按天模拟并查看趋势 |
| AA 实验 | `/api/experiments/{id}/aa-run` | 执行 AA 实验 |
| 触发分析 | `/api/trigger/analyze`, `/api/trigger/fields` | 触发条件分析与可用字段 |
| 样本量 | `/api/stats/sample-size`, `/api/stats/mde`, `/api/stats/power` | 样本量估算 |
| 报告 | `/api/experiments/{id}/report` | 生成 HTML 实验报告 |
| 数据集 | `/api/datasets` | 导入、列表、查看、删除数据集 |
| 代码执行 | `/api/code/execute`, `/api/code/execute-sql` | Python / SQL 自定义代码执行 |
| 审批 | `/api/experiments/{id}/submit-review`, `/approve`, `/reject` | 实验审批流程 |
| 用户 | `/api/auth/login`, `/register`, `/users` | 用户认证与角色管理 |
| 健康检查 | `/health` | 服务状态 |
