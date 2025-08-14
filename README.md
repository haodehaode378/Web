# 返修率分析系统

## 项目概述

返修率分析系统是一款专注于物料返修率数据可视化分析的 Web 应用。该系统能够帮助用户便捷查询特定物料在不同时间段内的四种关键返修率指标（ERI、YRR、LTR、FR），并通过直观的图表和详细的表格形式展示数据趋势与明细，为生产质量监控和决策提供数据支持。

## 核心功能

- **物料管理**：从数据库自动加载所有物料信息，支持下拉选择
- **时间筛选**：
  - 可自定义选择分析截止日期
  - 支持 1-24 个月的时间范围选择（默认 12 个月）
- **多维度数据展示**：
  - 返修率指标表格：展示各时间段内 ERI、YRR、LTR、FR 的具体数值
  - 分子分母明细表：展示各指标计算的原始数据
  - 趋势折线图：可视化展示各指标随时间的变化趋势
- **指标计算**：自动计算不同时间维度的返修率指标，包含 N/A 类别数据的特殊处理

## 技术架构

- **后端**：Python、FastAPI
- **前端**：HTML5、JavaScript、jQuery、ECharts、Bootstrap
- **数据库**：MySQL
- **依赖库**：pymysql（数据库连接）、uvicorn（ASGI 服务器）

## 项目结构

plaintext

```plaintext
.
├── html/                  # 前端资源目录
│   ├── index.html         # 主页面
│   ├── css/
│   │   └── style.css      # 自定义样式
│   ├── js/
│   │   └── script.js      # 前端交互逻辑
│   └── assets/            # 第三方资源
│       ├── jquery.min.js
│       ├── echarts.min.js
│       └── bootstrap.min.css
├── main.py                # FastAPI应用入口
├── query.py               # 数据库查询函数
├── tl9000.py              # 返修率计算核心逻辑
├── utils.py               # 工具函数（日期处理等）
├── config.py              # 配置文件（数据库连接参数）
└── README.md              # 项目说明文档
```

## 环境要求

- Python 3.7 及以上版本
- MySQL 5.7 及以上版本
- 必要 Python 库：
  - fastapi
  - uvicorn
  - pymysql

## 部署指南

1. **安装依赖**

   bash

   ```bash
   pip install fastapi uvicorn pymysql
   ```

2. **配置数据库**

   编辑config.py文件，修改数据库连接参数：

   ```python
   DB_CONFIG = {
       "host": "localhost",      # 数据库主机地址
       "user": "root",           # 数据库用户名
       "password": "123456",     # 数据库密码
       "database": "三江",       # 数据库名称
       "charset": "utf8mb4",
       "cursorclass": pymysql.cursors.DictCursor
   }
   ```

3. **启动应用**

   bash

   ```bash
   uvicorn main:app --reload
   ```

4. **访问系统**

   打开浏览器，访问 [http://127.0.0.1:8000](http://127.0.0.1:8000/) 即可使用系统

## 数据库设计

系统依赖以下核心数据表：

1. **material_info** - 物料信息表

   sql

   ```sql
   CREATE TABLE material_info (
       material_code VARCHAR(50) PRIMARY KEY,
       material_desc VARCHAR(255) NOT NULL
   );
   ```

2. **material_stock** - 物料生产 / 库存表

   sql

   ```sql
   CREATE TABLE material_stock (
       id INT AUTO_INCREMENT PRIMARY KEY,
       material_code VARCHAR(50) NOT NULL,
       quantity INT NOT NULL,
       date DATE NOT NULL,
       FOREIGN KEY (material_code) REFERENCES material_info(material_code)
   );
   ```

3. **repair_stats_sum** - 返修统计汇总表

   sql

   ```sql
   CREATE TABLE repair_stats_sum (
       id INT AUTO_INCREMENT PRIMARY KEY,
       board_code VARCHAR(50) NOT NULL,
       category VARCHAR(20) NOT NULL,
       count INT NOT NULL,
       repair_date DATE NOT NULL,
       FOREIGN KEY (board_code) REFERENCES material_info(material_code)
   );
   ```

## 指标说明

系统计算四种关键返修率指标，时间范围均以所选截止日期为基准：

- **ERI**：过去 1-6 个月的返修率
- **YRR**：过去 7-18 个月的返修率
- **LTR**：过去 19-35 个月的返修率
- **FR**：截止日期前 35 个月内的总返修率

> 注：所有指标计算均包含 N/A 类别返修数的 1/3 权重

## API 接口

1. **获取物料列表**
   - 地址：`/board/materials`
   - 方法：GET
   - 返回：物料列表 JSON 数组，包含`material_code`和`material_desc`字段
2. **获取返修率数据**
   - 地址：`/api/{board_id}?date={date}&months={months}`
   - 方法：GET
   - 参数：
     - `board_id`：物料编码（必填）
     - `date`：截止日期（格式：YYYY-MM-DD，可选，默认当前日期）
     - `months`：分析的月份数量（1-24，可选，默认 12）
   - 返回：包含各指标的分子、分母和比率数据

## 使用流程

1. 在物料选择下拉框中选择需要分析的物料
2. 选择分析截止日期（默认使用当前日期）
3. 选择需要分析的月份数量（1-24 个月）
4. 点击 "提交" 按钮获取分析数据
5. 查看表格中的详细数据和折线图趋势

## 注意事项

- 确保 MySQL 服务正常运行且连接参数配置正确
- 首次使用前需确保数据库中已创建所需表结构并导入基础数据
- 生产环境部署时，建议修改 CORS 配置以限制允许的源地址
- 对于大规模数据，建议为数据库表添加适当索引以提高查询性能

## 维护与扩展

- 新增返修率指标：可修改tl9000.py中的计算逻辑和前端页面展示部分
- 调整时间范围：修改相关函数中的月份参数配置
- 界面定制：可通过修改style.css和index.html调整页面样式

## 联系方式

如有问题或建议，请联系：3636617336@qq.com
