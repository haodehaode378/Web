# 返修率分析系统

## 项目简介

返修率分析系统是一个用于分析物料返修率数据的 Web 应用，支持查询特定物料在不同时间段内的 ERI、YRR、LTR 和 FR 四种返修率指标，并通过图表和表格形式直观展示数据趋势和明细。

## 功能特点

- 物料选择：从数据库中加载所有物料信息供用户选择
- 日期筛选：支持选择特定日期作为分析截止点
- 数据展示：
  - 以表格形式展示 12 个月的返修率数据
  - 以表格形式展示 12 个月的返修率分子分母明细数据
  - 以折线图形式展示 12 个月的返修率趋势变化
- 多指标支持：同时展示 ERI、YRR、LTR 和 FR 四种返修率指标

## 技术栈

- 后端：Python、FastAPI
- 前端：HTML、JavaScript、jQuery、ECharts、Bootstrap
- 数据库：MySQL
- 其他：pymysql（数据库连接）

## 项目结构

plaintext

```plaintext
.
├── html/                  # 前端静态文件目录
│   ├── index.html         # 主页面
│   ├── jquery.min.js      # jQuery库
│   ├── echarts.min.js     # ECharts图表库
│   └── bootstrap.min.css  # Bootstrap样式库
├── main.py                # FastAPI应用主入口
├── query.py               # 数据库查询相关函数
├── tl9000.py              # 返修率计算核心逻辑
└── README.md              # 项目说明文档
```

## 环境要求

- Python 3.7+
- MySQL 5.7+
- 所需 Python 库：
  - fastapi
  - uvicorn
  - pymysql
  - python-multipart

## 安装与部署

1. **安装依赖**

   bash

   ```bash
   pip install fastapi uvicorn pymysql python-multipart
   ```

2. **数据库配置**

   修改以下文件中的数据库连接参数：

   - query.py
   - tl9000.py

   python

   运行

   ```python
   conn = pymysql.connect(
       host='localhost',      # 数据库主机地址
       user='root',           # 数据库用户名
       password='123456',     # 数据库密码
       database='三江',       # 数据库名称
       charset='utf8mb4',
       cursorclass=pymysql.cursors.DictCursor
   )
   ```

3. **启动应用**

   bash

   ```bash
   uvicorn main:app --reload
   ```

4. **访问系统**

   打开浏览器，访问 [http://127.0.0.1:8000](http://127.0.0.1:8000/) 即可使用系统

## 数据库表结构说明

系统运行依赖以下数据库表（示例结构）：

1. **material_info** - 物料信息表

   sql

   ```sql
   CREATE TABLE material_info (
       material_code VARCHAR(50) PRIMARY KEY,
       material_desc VARCHAR(255) NOT NULL
   );
   ```

2. **material_stock** - 物料库存 / 生产表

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

## 核心功能说明

1. **物料加载**：系统启动时自动从数据库加载所有物料信息到下拉选择框
2. **日期处理**：
   - 默认使用当前日期作为分析截止点
   - 支持用户自定义选择截止日期
   - 自动计算截止日期前 12 个月的时间段作为分析范围
3. **返修率计算**：
   - ERI：计算过去 1-6 个月的返修率
   - YRR：计算过去 7-18 个月的返修率
   - LTR：计算过去 19-35 个月的返修率
   - FR：计算截止日期前 35 个月内的总返修率
   - 所有计算均包含 N/A 类别的 1/3 返修数
4. **数据可视化**：
   - 表格展示：清晰呈现每月各项返修率数据及分子分母明细
   - 折线图：直观展示 12 个月内各项返修率的变化趋势

## API 接口说明

1. **获取物料列表**
   - 地址：`/board/materials`
   - 方法：GET
   - 返回：物料列表 JSON，包含 material_code 和 material_desc
2. **获取返修率数据**
   - 地址：`/api/{board_id}?date={date}`
   - 方法：GET
   - 参数：
     - board_id：物料编码
     - date：截止日期（格式：YYYY-MM-DD）
   - 返回：包含 ERI、YRR、LTR、FR 四种类型的返修率数据，每种类型包含分子、分母和比率

## 使用说明

1. 在物料选择下拉框中选择需要分析的物料
2. 选择分析截止日期（默认为当前日期）
3. 点击 "提交" 按钮获取分析数据
4. 查看表格中的详细数据和图表中的趋势变化

## 注意事项

1. 确保数据库服务正常运行且连接参数正确
2. 首次使用前请确保数据库中已存在必要的表和数据
3. 生产环境中应修改 CORS 配置，限制允许的源地址
4. 大规模数据查询可能需要优化数据库索引以提高性能

## 维护与扩展

1. 如需添加新的返修率指标，可修改 tl9000.py 中的计算逻辑和前端页面的展示部分
2. 如需扩展时间范围，可调整相关函数中的 months 参数
3. 数据库连接信息应考虑使用配置文件管理，而非硬编码在代码中

## 联系方式

如有任何问题或建议，请联系3636617336@qq.com。
