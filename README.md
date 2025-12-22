# 智慧校园一卡通系统（数据库概论课程实习 2025）

本项目用于“数据库概论课程实习 2025”课程提交，围绕校园一卡通场景完成数据库设计、Web 应用实现与日志分析（Hadoop MapReduce）。读者包括助教与同学，可按步骤在本地复现实验并演示。

## 1. 项目简介

- 项目名称：智慧校园一卡通系统  
- 项目背景：数据库课程实习选题，以校园一卡通的“消费 + 充值 + 门禁 + 查询 + 统计 + 日志分析”为场景  
- 覆盖角色：学生 / 教职工 / 系统管理员  
- 核心功能概述：  
  - 消费、充值、余额查询  
  - 门禁通行记录与规则判定  
  - 账单与门禁记录查询  
  - 学院统计与导出  
  - 管理员维护人员、卡片、门禁点、商户  
  - 7 条复杂 SQL 查询（对应 3.5）  
  - MapReduce 日志统计（对应 3.6）  

## 2. 项目整体架构

- 架构模式：B/S 架构  
- 技术栈：  
  - 数据库：MySQL  
  - 后端：Flask  
  - 前端：HTML + CSS（模板渲染）  
  - 数据分析：Hadoop MapReduce（日志分析）  
- 模块划分：  
  - 数据库层：`schema.sql`  
  - 初始化与示例数据：`scripts/`  
  - Web 应用：`app/app.py` 与 `app/routes/`  
  - MapReduce 程序：`MapReduce/`  
  - 复杂查询脚本：`sql_queries/`  

## 3. 数据库设计说明（对应 3.1 / 3.2）

- E-R 设计思想：以“人（学生/教职工/管理员）—卡片—消费流水—门禁事件”为主线，配套“商户、建筑、门禁点、规则、学院/单位”等实体  
- 主要实体与联系（节选）：  
  - 学生、教职工、管理员  
  - 卡片  
  - 门禁点、门禁规则、门禁事件  
  - 商户、消费流水  
  - 学院/单位  
- 主键 / 外键设计：  
  - 学生 / 教职工使用自然主键（学号 / 工号）  
  - 交易流水、门禁事件使用自增主键  
  - 关键联系表（`student_card`、`staff_card`）保证一人一张 ACTIVE 卡的约束  
- 规范化思路：  
  - 以 3NF 为主，拆分人员、卡片、商户、门禁点等实体  
  - 明确多对多关系（如人员与卡片）用联系表实现  
  - 在冗余与查询效率之间平衡，保留必要外键字段用于统计与查询  
- 索引、视图、完整性约束设计思路：  
  - 对常用统计条件建立索引，如 `txn(card_id, txn_time)`、`access_event(access_point_id, event_time)`  
  - 通过 CHECK 约束与外键保证交易类型、金额与引用完整性  
  - 触发器用于业务约束（余额校验、卡片绑定约束）  

## 4. 数据准备与示例数据（对应 3.3）

本项目通过 SQL 与脚本生成课程要求的示例数据，满足数量与范围要求：  

- 使用 `schema.sql` 创建数据库表结构  
- 使用 `scripts/init_data.sql` 初始化：商户、建筑、门禁点、门禁规则、管理员与示例用户  
- 使用 `scripts/` 中脚本生成数据：  
  - `generate_users.py`：学生 30 人 + 教职工 10 人（均带卡片）  
  - `generate_txn.py`：每张卡 ≥ 6 条消费或充值  
  - `generate_access_event.py`：每张卡 ≥ 10 条门禁记录  
  - `generate_operation_log.py`：生成 4 列操作日志  
- 数据范围与固定内容符合课程要求：  
  - 人员不少于 30 人（已满足）  
  - 每人 ≥ 5 条消费或门禁记录（已满足）  
  - 时间范围：2025-12-14 至 2025-12-28  
  - 指定门禁点：  
    - 宿舍A栋（北门）  
    - 理科二号楼（西门）  
    - 图书馆（东门）  
    - 体育馆（南门）  
  - 指定商户：农园、学五、物美超市、文印店  
  - 管理员账户数量 ≥ 1（`init_data.sql` 已包含）  

## 5. 系统启动与运行说明

以下流程建议按顺序执行。  

### 5.1 创建数据库并导入表结构

1) 在 MySQL 中创建数据库 `campus_card`  
2) 执行 `schema.sql` 创建表结构  

### 5.2 初始化基础数据

- 执行 `scripts/init_data.sql`  
  - 初始化商户、建筑、门禁点、门禁规则  
  - 写入 1 个管理员与 1 个示例学生、1 个示例教职工  

### 5.3 生成示例数据

- 确认 `scripts/db.py` 的数据库连接参数与本地一致  
- 按顺序运行：  
  1) `scripts/generate_users.py`  
  2) `scripts/generate_txn.py`  
  3) `scripts/generate_access_event.py`  
  4) `scripts/generate_operation_log.py`  

### 5.4 启动 Web 系统

- 安装依赖：`requirements.txt`  
- 检查 `app/config.py` 中的数据库账号与密码  
- 运行 `app/app.py` 启动 Flask 服务  
- 浏览器访问 `http://127.0.0.1:5000`  

### 5.5 登录系统（使用 init_data 中的三个已知账户）

init_data 已提供以下账号（账号 ID 为已知，密码为 bcrypt 密文，可按需替换为可记忆明文）：  

- 管理员：`admin`  
- 学生：`2300000001`  
- 教职工：`T0001`  

> 说明：`generate_users.py` 生成的学生/教职工默认密码分别为 `stu123` / `staff123`，便于本地测试。  

登录后界面与权限差异：  

- 学生：个人余额、账单、门禁记录、个人信息修改、模拟消费/充值  
- 教职工：学院范围统计与导出、修改本学院学生卡片状态  
- 管理员：人员管理、卡片管理、门禁点管理、商户管理、自由查询、MapReduce 任务执行  

## 6. 用户功能说明（对应 3.4）

### 学生功能

- 登录  
- 查询余额与账单  
- 模拟消费 / 充值  
- 查看门禁记录  
- 修改部分个人信息（联系方式、密码）  
- 权限限制：仅能访问本人数据  

### 教职工功能

- 查看个人信息  
- 查看本人及学院范围内的统计  
- 导出学院统计报表（CSV）  
- 修改本学院学生卡片状态  
  - 当前实现为教职工权限操作；如需管理员审批，可在后续扩展  

### 管理员功能

- 人员管理（学生 / 教职工 / 管理员）  
- 卡片管理（发卡、挂失、冻结、解绑）  
- 门禁点与规则管理  
- 商户管理  
- 自由查询数据库（仅允许 SELECT）  
- 执行课程要求中的 7 条复杂查询（`sql_queries/1.sql` ~ `sql_queries/7.sql`）  

## 7. 查询、触发器与权限管理（对应 3.5）

### 7 条复杂 SQL 查询（已实现）

文件位置：`sql_queries/`  

1. 3.5-1：姓名匹配“王_明%”的学生，统计其截止 2025-12-21 的消费总额，并展示最近一次门禁通行信息  
2. 3.5-2：找出“人均消费低于全体平均值”的人员列表  
3. 3.5-3：统计 2025-12-15 之后消费总额最高的前 10 人，输出姓名、电话、次数与总额  
4. 3.5-4：找出通行次数最多的门禁点及其管理单位  
5. 3.5-5：智能学院学生在 2025-12-14~12-19 的“每日平均消费最高商户”，并列出该商户当日消费明细  
6. 3.5-6：统计每日消费次数 ≥ 智能学院平均值 2 倍的人员与日期  
7. 3.5-7：统计计算机学院学生在理科二号楼夜间（22:00-06:00）通行次数  

### 索引与查询优化思路

- `schema.sql` 中已对交易、门禁、规则等高频查询字段建立索引  
- 典型优化：按卡号 + 时间范围、按门禁点 + 时间范围、按规则类型进行索引  
- `sql_queries/summary.md` 给出了复杂查询的分析与索引建议  

### 触发器设计

- 交易触发器：`trg_txn_before_insert`  
  - 校验卡片状态与余额  
  - 自动更新余额（消费扣减、充值增加）  
- 卡片绑定与激活触发器：  
  - 保证一人只能绑定一张 ACTIVE 卡  
- 前端消费页面展示“今日累计消费 + 当前余额”，与触发器更新保持一致  

### 用户权限边界

- 学生：仅查看/操作本人卡片与交易  
- 教职工：仅查看本学院统计，并可修改本学院学生卡片状态  
- 管理员：全局管理与只读查询权限  

## 8. MapReduce 日志分析（对应 3.6）

### 日志格式（4 列）

`日期  时间  用户ID  操作类型`  
示例：`2025/12/15 09:30:12 2300000001 pay`  

### 日志生成方式

- Web 应用中，用户操作会写入日志：`app/logs/user_operation_log.txt`  
- 也可运行 `scripts/generate_operation_log.py` 生成模拟日志  
  - 若脚本输出在 `MapReduce/user_operation_log.txt`，可手动复制到 `app/logs/` 或修改 `MapReduce/run1.sh` / `MapReduce/run2.sh` 的输入路径  

### Hadoop 运行模式

- Hadoop Streaming 单机模式  
- 需要配置 `HADOOP_HOME` 环境变量  

### MapReduce 两个统计任务

1. 不同操作的总次数统计（`MapReduce/run1.sh`）  
2. 操作总数排名前十用户的操作分布（`MapReduce/run2.sh`）  

### 运行方式

- 命令行运行：`MapReduce/run1.sh`、`MapReduce/run2.sh`  
- 管理员后台运行：登录管理员 → MapReduce 页面执行  

## 9. 项目目录结构

```
CampusCard/
├─ app（源代码）/
│  ├─ app.py
│  ├─ config.py
│  ├─ routes/
│  ├─ services/
│  ├─ templates/
│  └─ logs/
├─ scripts（示例数据）/
│  ├─ init_data.sql
│  ├─ generate_users.py
│  ├─ generate_txn.py
│  ├─ generate_access_event.py
│  └─ generate_operation_log.py
├─ MapReduce/
│  ├─ mapper1.py
│  ├─ reducer1.py
│  ├─ mapper2a.py
│  ├─ reducer2a.py
│  ├─ mapper2b.py
│  ├─ reducer2b.py
│  ├─ run1.sh
│  └─ run2.sh
├─ sql_queries（3.5 SQL程序）/
│  ├─ 1.sql
│  ├─ 2.sql
│  ├─ 3.sql
│  ├─ 4.sql
│  ├─ 5.sql
│  ├─ 6.sql
│  └─ 7.sql
├─ schema.sql （数据库架构）
├─ ER.png （ER图）
├─ relation_schema.png （关系模式图）
├─ division.txt （小组分工）
└─ README.md
```

## 10. 提交说明

对照课程要求，提交材料包括：  

- E-R 图（`ER.png`）  
- 关系模式表（`relation_schema.png`）  
- SQL 程序（`schema.sql` 与 `sql_queries/`）  
- 示例数据（`scripts/` 生成与 `init_data.sql`）  
- 源代码（`app/`、`MapReduce/`）  
- 小组分工 （`division.txt`）
- README（本文件，位于项目根目录 `README.md`）  
