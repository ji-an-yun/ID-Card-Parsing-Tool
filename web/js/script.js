// 等待DOM加载完成
document.addEventListener('DOMContentLoaded', function() {
    // 获取表单和结果元素
    const form = document.getElementById('queryForm');
    const batchForm = document.getElementById('batchQueryForm');
    const resultDiv = document.getElementById('result');
    const pagination = document.getElementById('pagination');
    const prevPageBtn = document.getElementById('prevPage');
    const nextPageBtn = document.getElementById('nextPage');
    const pageInfo = document.getElementById('pageInfo');
    
    // 分页相关变量
    let currentPage = 1;
    let totalPages = 1;
    let batchResults = [];
    const pageSize = 5; // 每页显示5条结果
    
    // 标签页切换功能
    const tabBtns = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.tab-content');
    
    tabBtns.forEach(btn => {
        btn.addEventListener('click', function() {
            const tabId = this.getAttribute('data-tab');
            
            // 更新标签按钮状态
            tabBtns.forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            
            // 更新标签内容状态
            tabContents.forEach(content => content.classList.remove('active'));
            document.getElementById(`${tabId}-tab`).classList.add('active');
        });
    });
    
    // 添加身份证号输入限制
    function addSfzInputRestriction(inputElement) {
        // 实时限制输入字符
        inputElement.addEventListener('input', function(e) {
            // 只允许输入数字和X/x
            this.value = this.value.replace(/[^0-9Xx]/g, '');
            // 限制长度为18位
            if (this.value.length > 18) {
                this.value = this.value.substring(0, 18);
            }
        });
        
        // 限制粘贴内容
        inputElement.addEventListener('paste', function(e) {
            const clipboardData = e.clipboardData || window.clipboardData;
            const pastedText = clipboardData.getData('text');
            // 只允许粘贴数字和X/x
            const filteredText = pastedText.replace(/[^0-9Xx]/g, '').substring(0, 18);
            e.preventDefault();
            this.value = filteredText;
        });
    }
    
    // 为单个查询的身份证号输入框添加限制
    const sfzInput = document.getElementById('sfz');
    addSfzInputRestriction(sfzInput);
    
    // 为批量查询的身份证号输入框添加限制
    function addBatchSfzRestrictions() {
        const sfzInputs = document.querySelectorAll('input[name="batch_sfz[]"]');
        sfzInputs.forEach(input => {
            addSfzInputRestriction(input);
        });
    }
    
    // 初始为现有批量查询输入框添加限制
    addBatchSfzRestrictions();
    
    // 监听添加行按钮，为新添加的输入框添加限制
    document.getElementById('addRow').addEventListener('click', function() {
        setTimeout(addBatchSfzRestrictions, 100); // 延迟执行，确保新行已添加
    });
    
    // 监听单个查询表单提交事件
    form.addEventListener('submit', function(e) {
        // 阻止默认提交行为
        e.preventDefault();
        
        // 获取表单数据
        const name = document.getElementById('name').value;
        const sfz = document.getElementById('sfz').value;
        
        // 验证身份证号长度
        if (sfz.length !== 18) {
            resultDiv.innerHTML = '<div style="color: red; text-align: center; padding: 20px;">错误：身份证号长度必须为18位！</div>';
            resultDiv.classList.add('show');
            return;
        }
        
        // 验证身份证号格式
        if (!validateSfz(sfz)) {
            resultDiv.innerHTML = '<div style="color: red; text-align: center; padding: 20px;">错误：请输入有效的18位身份证号！</div>';
            resultDiv.classList.add('show');
            return;
        }
        
        // 显示加载状态
        resultDiv.innerHTML = '<div style="text-align: center; padding: 20px;">查询中...</div>';
        resultDiv.classList.add('show');
        
        // 发送POST请求到服务器
        fetch('/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded'
            },
            body: `name=${encodeURIComponent(name)}&sfz=${encodeURIComponent(sfz)}`
        })
        .then(response => response.text())
        .then(data => {
            // 解析响应数据
            try {
                const result = JSON.parse(data);
                // 显示结果
                displayResult(result);
            } catch (error) {
                // 显示错误信息
                resultDiv.innerHTML = `<div style="color: red; text-align: center; padding: 20px;">错误：${error.message}</div>`;
            }
        })
        .catch(error => {
            // 显示网络错误
            resultDiv.innerHTML = `<div style="color: red; text-align: center; padding: 20px;">网络错误：${error.message}</div>`;
        });
    });
    
    // 添加行按钮点击事件
    document.getElementById('addRow').addEventListener('click', function() {
        const tbody = document.querySelector('#batchTable tbody');
        const newRow = document.createElement('tr');
        newRow.innerHTML = `
            <td><input type="text" name="batch_name[]" placeholder="请输入姓名" required></td>
            <td><input type="text" name="batch_sfz[]" placeholder="请输入18位身份证号" required></td>
        `;
        tbody.appendChild(newRow);
    });
    
    // 删除最后一行按钮点击事件
    document.getElementById('removeRow').addEventListener('click', function() {
        const tbody = document.querySelector('#batchTable tbody');
        const rows = tbody.querySelectorAll('tr');
        if (rows.length > 1) {
            tbody.removeChild(rows[rows.length - 1]);
        } else {
            resultDiv.innerHTML = '<div style="color: red; text-align: center; padding: 20px;">错误：至少保留一行数据！</div>';
            resultDiv.classList.add('show');
        }
    });
    
    // 监听批量查询表单提交事件
    batchForm.addEventListener('submit', function(e) {
        // 阻止默认提交行为
        e.preventDefault();
        
        // 从表格中获取数据
        const rows = document.querySelectorAll('#batchTable tbody tr');
        const batchItems = [];
        
        for (const row of rows) {
            const nameInput = row.querySelector('input[name="batch_name[]"]');
            const sfzInput = row.querySelector('input[name="batch_sfz[]"]');
            
            const name = nameInput.value.trim();
            const sfz = sfzInput.value.trim();
            
            // 验证数据
            if (!name) {
                resultDiv.innerHTML = '<div style="color: red; text-align: center; padding: 20px;">错误：请输入姓名！</div>';
                resultDiv.classList.add('show');
                nameInput.focus();
                return;
            }
            
            if (!sfz) {
                resultDiv.innerHTML = '<div style="color: red; text-align: center; padding: 20px;">错误：请输入身份证号！</div>';
                resultDiv.classList.add('show');
                sfzInput.focus();
                return;
            }
            
            // 验证身份证号长度
            if (sfz.length !== 18) {
                resultDiv.innerHTML = '<div style="color: red; text-align: center; padding: 20px;">错误：身份证号长度必须为18位！</div>';
                resultDiv.classList.add('show');
                sfzInput.focus();
                return;
            }
            
            if (!validateSfz(sfz)) {
                resultDiv.innerHTML = `<div style="color: red; text-align: center; padding: 20px;">错误：身份证号 ${sfz} 格式无效！</div>`;
                resultDiv.classList.add('show');
                sfzInput.focus();
                return;
            }
            
            batchItems.push({ name, sfz });
        }
        
        // 显示加载状态
        resultDiv.innerHTML = '<div style="text-align: center; padding: 20px;">批量查询中...</div>';
        resultDiv.classList.add('show');
        
        // 发送POST请求到服务器
        fetch('/batch', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(batchItems)
        })
        .then(response => response.text())
        .then(data => {
            // 解析响应数据
            try {
                const results = JSON.parse(data);
                // 显示批量查询结果
                displayBatchResult(results);
            } catch (error) {
                // 显示错误信息
                resultDiv.innerHTML = `<div style="color: red; text-align: center; padding: 20px;">错误：${error.message}</div>`;
            }
        })
        .catch(error => {
            // 显示网络错误
            resultDiv.innerHTML = `<div style="color: red; text-align: center; padding: 20px;">网络错误：${error.message}</div>`;
        });
    });
    
    // 监听Excel查询表单提交事件
    const excelForm = document.getElementById('excelQueryForm');
    if (excelForm) {
        excelForm.addEventListener('submit', function(e) {
            // 阻止默认提交行为
            e.preventDefault();
            
            // 获取文件输入
            const fileInput = document.getElementById('excelFile');
            const file = fileInput.files[0];
            
            // 验证文件
            if (!file) {
                resultDiv.innerHTML = '<div style="color: red; text-align: center; padding: 20px;">错误：请选择Excel文件！</div>';
                resultDiv.classList.add('show');
                return;
            }
            
            // 验证文件类型
            const validExtensions = ['.xlsx', '.xls'];
            const fileName = file.name.toLowerCase();
            const hasValidExtension = validExtensions.some(ext => fileName.endsWith(ext));
            
            if (!hasValidExtension) {
                resultDiv.innerHTML = '<div style="color: red; text-align: center; padding: 20px;">错误：请选择有效的Excel文件！</div>';
                resultDiv.classList.add('show');
                return;
            }
            
            // 显示加载状态
            resultDiv.innerHTML = '<div style="text-align: center; padding: 20px;">处理Excel文件中...</div>';
            resultDiv.classList.add('show');
            
            // 创建FormData对象
            const formData = new FormData();
            formData.append('excelFile', file);
            
            // 检查web预览复选框
            const webPreviewCheckbox = document.getElementById('webPreview');
            if (webPreviewCheckbox && webPreviewCheckbox.checked) {
                formData.append('webPreview', 'true');
            }
            
            // 发送POST请求到服务器
            fetch('/excel', {
                method: 'POST',
                body: formData
            })
            .then(response => {
                if (!response.ok) {
                    return response.json().then(error => {
                        throw new Error(error.error || '处理失败');
                    }).catch(() => {
                        throw new Error('服务器返回错误');
                    });
                }
                
                // 检查web预览复选框状态
                const webPreviewChecked = webPreviewCheckbox && webPreviewCheckbox.checked;
                
                // 先获取响应文本，检查是否为JSON
                return response.text().then(text => {
                    try {
                        // 尝试解析JSON
                        const results = JSON.parse(text);
                        
                        if (webPreviewChecked) {
                            // Web预览模式，显示结果
                            if (Array.isArray(results) && results.length === 0) {
                                resultDiv.innerHTML = '<div style="text-align: center; padding: 20px;">没有查询结果</div>';
                            } else if (Array.isArray(results)) {
                                // 使用批量查询结果的显示方式
                                batchResults = results;
                                totalPages = Math.ceil(results.length / pageSize);
                                currentPage = 1;
                                showBatchPage(currentPage);
                            } else {
                                throw new Error('服务器返回的JSON格式不正确');
                            }
                        } else {
                            // 常规模式，将JSON数据转换为CSV并下载
                            if (Array.isArray(results)) {
                                // 生成CSV内容
                                const headers = ['姓名', '身份证号', '行政区', '出生日期', '性别', '属相', '星座', '星座类型', '虚岁', '周岁'];
                                const csvContent = [
                                    headers.join(','),
                                    ...results.map(row => [
                                        row.name,
                                        row.sfz,
                                        row.xzqh,
                                        row.birthday,
                                        row.sex,
                                        row.sx,
                                        row.xz,
                                        row.xz_sx,
                                        row.xs,
                                        row.zs
                                    ].join(','))
                                ].join('\n');
                                
                                // 创建Blob并下载
                                const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
                                const url = URL.createObjectURL(blob);
                                const a = document.createElement('a');
                                a.href = url;
                                a.download = '查询结果.csv';
                                document.body.appendChild(a);
                                a.click();
                                document.body.removeChild(a);
                                URL.revokeObjectURL(url);
                                
                                // 显示成功信息
                                resultDiv.innerHTML = '<div style="color: green; text-align: center; padding: 20px;">查询结果已转换为CSV文件并下载！</div>';
                            } else {
                                throw new Error('服务器返回的JSON格式不正确');
                            }
                        }
                    } catch (parseError) {
                        // 解析失败，可能是Excel文件
                        if (!webPreviewChecked) {
                            // 尝试以blob形式处理
                            const blob = new Blob([text], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' });
                            const url = URL.createObjectURL(blob);
                            const a = document.createElement('a');
                            a.href = url;
                            a.download = '查询结果.xlsx';
                            document.body.appendChild(a);
                            a.click();
                            document.body.removeChild(a);
                            URL.revokeObjectURL(url);
                            
                            // 显示成功信息
                            resultDiv.innerHTML = '<div style="color: green; text-align: center; padding: 20px;">Excel文件处理成功，结果已下载！</div>';
                        } else {
                            // Web预览模式，但解析失败
                            resultDiv.innerHTML = `<div style="color: red; text-align: center; padding: 20px;">错误：${parseError.message}</div>`;
                        }
                    }
                });
            })
            .catch(error => {
                // 显示错误信息
                resultDiv.innerHTML = `<div style="color: red; text-align: center; padding: 20px;">错误：${error.message}</div>`;
            });
        });
    }
    
    // 计算身份证号校验码
    function calculateCheckCode(sfz) {
        // 前17位数字
        const factors = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2];
        const codes = ['1', '0', 'X', '9', '8', '7', '6', '5', '4', '3', '2'];
        
        let sum = 0;
        for (let i = 0; i < 17; i++) {
            sum += parseInt(sfz[i]) * factors[i];
        }
        
        return codes[sum % 11];
    }
    
    // 验证身份证号格式
    function validateSfz(sfz) {
        // 验证格式
        if (!/^[1-9]\d{5}(18|19|20)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])\d{3}[0-9Xx]$/.test(sfz)) {
            return false;
        }
        
        // 验证校验码
        const checkCode = calculateCheckCode(sfz);
        const lastChar = sfz[17].toUpperCase();
        return checkCode === lastChar;
    }
    
    // 显示单个查询结果
    function displayResult(result) {
        resultDiv.innerHTML = `
            <h2>查询结果</h2>
            <div class="result-item"><span class="result-label">姓名：</span>${result.name}</div>
            <div class="result-item"><span class="result-label">身份证号：</span>${result.sfz}</div>
            <div class="result-item"><span class="result-label">行政区：</span>${result.xzqh}</div>
            <div class="result-item"><span class="result-label">出生日期：</span>${result.birthday}</div>
            <div class="result-item"><span class="result-label">性别：</span>${result.sex}</div>
            <div class="result-item"><span class="result-label">属相：</span>${result.sx}</div>
            <div class="result-item"><span class="result-label">星座：</span>${result.xz}</div>
            <div class="result-item"><span class="result-label">星座类型：</span>${result.xz_sx}</div>
            <div class="result-item"><span class="result-label">虚岁：</span>${result.xs}</div>
            <div class="result-item"><span class="result-label">周岁：</span>${result.zs}</div>
        `;
        resultDiv.classList.add('show');
    }
    
    // 显示批量查询结果（带分页）
    function displayBatchResult(results) {
        batchResults = results;
        totalPages = Math.ceil(results.length / pageSize);
        currentPage = 1;
        
        // 显示第一页结果
        showBatchPage(currentPage);
    }
    
    // 显示指定页的批量查询结果
    function showBatchPage(page) {
        let html = '<h2>批量查询结果</h2>';
        
        if (batchResults.length === 0) {
            html += '<div style="text-align: center; padding: 20px;">没有查询结果</div>';
            pagination.style.display = 'none';
        } else {
            // 计算当前页的起始和结束索引
            const startIndex = (page - 1) * pageSize;
            const endIndex = Math.min(startIndex + pageSize, batchResults.length);
            const pageResults = batchResults.slice(startIndex, endIndex);
            
            // 显示当前页的结果
            pageResults.forEach((result, index) => {
                const actualIndex = startIndex + index + 1;
                html += `
                    <div class="batch-result-item">
                        <h3>结果 ${actualIndex}</h3>
                        <div class="result-item"><span class="result-label">姓名：</span>${result.name}</div>
                        <div class="result-item"><span class="result-label">身份证号：</span>${result.sfz}</div>
                        <div class="result-item"><span class="result-label">行政区：</span>${result.xzqh}</div>
                        <div class="result-item"><span class="result-label">出生日期：</span>${result.birthday}</div>
                        <div class="result-item"><span class="result-label">性别：</span>${result.sex}</div>
                        <div class="result-item"><span class="result-label">属相：</span>${result.sx}</div>
                        <div class="result-item"><span class="result-label">星座：</span>${result.xz}</div>
                        <div class="result-item"><span class="result-label">星座类型：</span>${result.xz_sx}</div>
                        <div class="result-item"><span class="result-label">虚岁：</span>${result.xs}</div>
                        <div class="result-item"><span class="result-label">周岁：</span>${result.zs}</div>
                    </div>
                `;
            });
            
            // 更新分页信息
            pageInfo.textContent = `第 ${page} 页，共 ${totalPages} 页`;
            prevPageBtn.disabled = page === 1;
            nextPageBtn.disabled = page === totalPages;
            pagination.style.display = 'flex';
        }
        
        resultDiv.innerHTML = html;
        resultDiv.classList.add('show');
    }
    
    // 分页按钮点击事件
    prevPageBtn.addEventListener('click', function() {
        if (currentPage > 1) {
            currentPage--;
            showBatchPage(currentPage);
        }
    });
    
    nextPageBtn.addEventListener('click', function() {
        if (currentPage < totalPages) {
            currentPage++;
            showBatchPage(currentPage);
        }
    });
});

// 显示免责声明弹窗
function showDisclaimer() {
    document.getElementById('disclaimer-modal').style.display = 'block';
}

// 显示使用限制弹窗
function showUsageRestrictions() {
    document.getElementById('restrictions-modal').style.display = 'block';
}

// 关闭弹窗
function closeModal(modalId) {
    document.getElementById(modalId).style.display = 'none';
}

// 点击弹窗外部关闭弹窗
window.onclick = function(event) {
    if (event.target.classList.contains('modal')) {
        event.target.style.display = 'none';
    }
}