let chart = null;

$(function () {
    const materialSelect = document.getElementById('materialSelect');
    chart = echarts.init(document.getElementById('container'));

    // 初始化 ECharts 空配置
    chart.setOption({
        xAxis: { type: 'category', data: [] },
        yAxis: { type: 'value' },
        series: []
    });

    // 设置默认日期
    const today = new Date();
    const defaultDate = `${today.getFullYear()}-${(today.getMonth() + 1).toString().padStart(2, '0')}-${today.getDate().toString().padStart(2, '0')}`;
    document.getElementById('selectDate').value = defaultDate;

    // 初始化表格月份标题
    generateMonthHeaders(defaultDate);

    // 加载物料数据
    fetch('/board/materials')
        .then(response => response.json())
        .then(data => {
            const defaultOption = document.createElement('option');
            defaultOption.value = '';
            defaultOption.textContent = '请选择物料';
            defaultOption.disabled = true;
            defaultOption.selected = true;
            materialSelect.appendChild(defaultOption);

            data.forEach(material => {
                const option = document.createElement('option');
                option.value = material.material_code;
                option.textContent = `${material.material_code} - ${material.material_desc}`;
                materialSelect.appendChild(option);
            });
        })
        .catch(error => {
            console.error('加载物料失败:', error);
            materialSelect.innerHTML = '';
            const errorOption = document.createElement('option');
            errorOption.value = '';
            errorOption.textContent = '加载失败，请刷新页面';
            materialSelect.appendChild(errorOption);
        });
});

// 窗口 resize 时重新渲染图表
$(window).resize(function () {
    console.log('窗口大小改变，重新渲染图表');
    if (chart) {
        chart.resize();
    }
});

// 生成月份标题
function generateMonthHeaders(selectedDate, monthCount) {
    const resultTable = document.getElementById('resultTable');
    const numeratorTable = document.getElementById('numeratorDenominatorTable');

    [resultTable, numeratorTable].forEach(table => {
        const headerRow = table.rows[0];
        // 清空现有标题
        while (headerRow.cells.length > 1) {
            headerRow.deleteCell(1);
        }
        // 生成月份标题
        const months = getMonths(selectedDate, monthCount);
        months.forEach(month => {
            const th = document.createElement('th');
            th.textContent = month;
            headerRow.appendChild(th);
        });
        // 初始化数据行
        for (let i = 1; i <= 4; i++) {
            const row = table.rows[i];
            while (row.cells.length > 1) {
                row.deleteCell(1);
            }
            for (let j = 0; j < monthCount; j++) {
                const cell = row.insertCell(-1);
                cell.textContent = table.id === 'resultTable' ? '0.00' : '0/0';
            }
        }
    });
}

// 获取月份数组
function getMonths(dateStr, monthCount) {
    const selectedDate = new Date(dateStr);
    const result = [];

    for (let i = monthCount - 1; i >= 0; i--) {
        const date = new Date(selectedDate);
        date.setMonth(date.getMonth() - i);
        const year = date.getFullYear();
        const month = (date.getMonth() + 1).toString().padStart(2, '0');
        result.push(`${year}-${month}`);
    }
    return result;
}

// 提交处理
async function handleSubmit(event) {
    event.preventDefault();
    const boardId = document.getElementById('materialSelect').value;
    const selectedDate = document.getElementById('selectDate').value;
    const monthCount = parseInt(document.getElementById('monthsSelect').value);

    if (!boardId) {
        alert('请选择物料！');
        return;
    }

    try {
        // 生成月份标题
        generateMonthHeaders(selectedDate, monthCount);

        // 调用后端接口
        const response = await fetch(`/api/${boardId}?date=${selectedDate}&months=${monthCount}`, {
            method: 'GET',
        });

        if (!response.ok) {
            throw new Error('请求失败: ' + response.status);
        }

        const result = await response.json();
        fillTable(result, monthCount);
        fillNumeratorDenominatorTable(result, monthCount);
        drawStackedLineChart(result, selectedDate, monthCount);

    } catch (error) {
        console.error('提交失败:', error);
        alert('获取数据失败，请重试！');
    }
}

// 填充表格数据
function fillTable(data, monthCount) {
    const table = document.getElementById('resultTable');
    const rowIndexMap = { ERI: 1, YRR: 2, LTR: 3, FR: 4 };

    Object.keys(rowIndexMap).forEach(key => {
        const rowIndex = rowIndexMap[key];
        const row = table.rows[rowIndex];
        const rawData = data[key]?.rate || [];

        // 动态填充列
        for (let col = 1; col <= monthCount; col++) {
            const value = rawData[col - 1];
            let formatted = '0.00';

            if (value !== undefined && !isNaN(value)) {
                formatted = Number(value).toFixed(2);
            }

            // 确保单元格存在
            if (col < row.cells.length) {
                row.cells[col].textContent = formatted;
            } else {
                const cell = row.insertCell(-1);
                cell.textContent = formatted;
            }
        }

        // 移除多余单元格
        while (row.cells.length > monthCount + 1) {
            row.deleteCell(row.cells.length - 1);
        }
    });
}

// 填充分子分母表格
function fillNumeratorDenominatorTable(data, monthCount) {
    const table = document.getElementById('numeratorDenominatorTable');
    const rowIndexMap = { ERI: 1, YRR: 2, LTR: 3, FR: 4 };

    Object.keys(rowIndexMap).forEach(key => {
        const rowIndex = rowIndexMap[key];
        const row = table.rows[rowIndex];
        const numerators = data[key]?.numerator || [];
        const denominators = data[key]?.denominator || [];

        // 动态填充列
        for (let col = 1; col <= monthCount; col++) {
            const num = numerators[col - 1] || 0;
            const den = denominators[col - 1] || 0;

            if (col < row.cells.length) {
                row.cells[col].textContent = `${num}/${den}`;
            } else {
                const cell = row.insertCell(-1);
                cell.textContent = `${num}/${den}`;
            }
        }

        // 移除多余单元格
        while (row.cells.length > monthCount + 1) {
            row.deleteCell(row.cells.length - 1);
        }
    });
}

// 绘制折线图
function drawStackedLineChart(data, selectedDate, monthCount) {
    const months = getMonths(selectedDate, monthCount);

    // 提取数据
    const eriData = data.ERI?.rate || [];
    const yrrData = data.YRR?.rate || [];
    const ltrData = data.LTR?.rate || [];
    const frData = data.FR?.rate || [];

    // ECharts 配置
    const option = {
        title: {
            text: '返修率趋势图',
            left: 'center'
        },
        tooltip: {
            trigger: 'axis'
        },
        legend: {
            data: ['ERI', 'YRR', 'LTR', 'FR'],
            bottom: 10
        },
        grid: {
            left: '3%',
            right: '4%',
            bottom: '15%',
            top: '15%',
            containLabel: true
        },
        xAxis: {
            type: 'category',
            boundaryGap: false,
            data: months
        },
        yAxis: {
            type: 'value',
            axisLabel: {
                formatter: '{value}%'
            }
        },
        series: [
            {
                name: 'ERI',
                type: 'line',
                data: eriData.map(v => v.toFixed(2))
            },
            {
                name: 'YRR',
                type: 'line',
                data: yrrData.map(v => v.toFixed(2))
            },
            {
                name: 'LTR',
                type: 'line',
                data: ltrData.map(v => v.toFixed(2))
            },
            {
                name: 'FR',
                type: 'line',
                data: frData.map(v => v.toFixed(2))
            }
        ]
    };

    chart.setOption(option);
}