"""
身份证信息解析工具 - 主程序

重要声明：
本工具仅用于身份证号的格式解析和算法计算，不具备官方身份验证功能。
使用本工具即表示您同意遵守所有使用限制和免责声明。

作者：林子奇
许可证：MIT License
"""

import json
import sqlite3
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse
from datetime import datetime
import csv
import io
import webbrowser

# 尝试导入Excel处理库，如果失败则使用备用方案
try:
    import xlrd
    import openpyxl
    HAS_EXCEL_SUPPORT = True
except ImportError:
    HAS_EXCEL_SUPPORT = False
    print("警告：xlrd或openpyxl未安装，将使用CSV作为备用方案")

# 全局变量
D_DAY = datetime.now()

# 配置常量
SERVER_PORT = 8080
DATABASE_NAME = 'sql/data.db'

# 使用限制常量
MAX_BATCH_SIZE = 1000  # 批量处理最大数量限制

def show_legal_notice():
    """
    显示法律声明和使用警告
    """
    notice = """
    ╔══════════════════════════════════════════════════════════════════╗
    ║                    身份证信息解析工具 - 法律声明                  ║
    ╠══════════════════════════════════════════════════════════════════╣
    ║  重要提示：                                                        ║
    ║  1. 本工具仅用于身份证号的格式解析，不具备官方验证功能              ║
    ║  2. 解析结果仅供参考，不能作为身份验证的法律依据                    ║
    ║  3. 用户须确保数据来源合法，并独立承担全部法律责任                  ║
    ║  4. 严禁用于非法收集个人信息、欺诈等违法犯罪活动                    ║
    ║                                                                   ║
    ║  使用本工具即表示您已阅读并同意：                                  ║
    ║  - DISCLAIMER.md (免责声明)                                       ║
    ║  - USAGE_RESTRICTIONS.md (使用限制)                               ║
    ║                                                                   ║
    ║  作者不对任何违法使用行为承担责任。                                ║
    ╚══════════════════════════════════════════════════════════════════╝
    """
    print(notice)

def validate_batch_size(items):
    """
    验证批量处理数量是否在限制范围内
    :param items: 待处理的项目列表
    :return: (是否合法, 错误信息)
    """
    if len(items) > MAX_BATCH_SIZE:
        return False, f"批量处理数量超过限制（最大{MAX_BATCH_SIZE}条），请分批处理"
    return True, None

# 初始化数据库表
def init_db():
    """
    初始化数据库表
    """
    pass

# 调用初始化函数
init_db()
def get_region_info(region_code):
    """
    获取行政区划信息，优先使用 data/new 表，若不存在则使用 data/old 表
    :param region_code: 行政区划代码
    :return: 行政区划名称，若从 old 表获取则注明为旧数据
    """
    try:
        conn = sqlite3.connect('sql/data.db')
        cursor = conn.cursor()
        
        try:
            # 构建完整地区层级的代码列表
            province_code = region_code[:2] + '0000'  # 省级代码：前2位 + 0000
            city_code = region_code[:4] + '00'       # 市级代码：前4位 + 00
            county_code = region_code                 # 县级代码：完整6位
            
            # 优先使用 new 表
            region_names = []
            
            # 检查 new 表中的省级、市级、县级代码
            for code in [province_code, city_code, county_code]:
                cursor.execute("SELECT name FROM new WHERE code = ?", (code,))
                result = cursor.fetchone()
                if result:
                    region_names.append(result[0])
                else:
                    # 如果 new 表中缺少任何一级，跳出循环，使用 old 表
                    break
            
            # 如果从 new 表获取到完整的三级地区名称
            if len(region_names) == 3:
                return ''.join(region_names)
            
            # 如果 new 表没有完整数据，使用 old 表
            region_names_old = []
            
            # 检查 old 表中的省级、市级、县级代码
            for code in [province_code, city_code, county_code]:
                cursor.execute("SELECT name FROM old WHERE code = ?", (code,))
                result = cursor.fetchone()
                if result:
                    region_names_old.append(result[0])
                else:
                    # 如果 old 表中缺少任何一级，跳出循环
                    break
            
            # 如果从 old 表获取到完整的三级地区名称
            if len(region_names_old) == 3:
                # 从 old 表获取的数据，显示旧数据后缀
                return ''.join(region_names_old) + " (旧数据，不会在新的身份证中出现)"
            
            # 如果两者都没有完整数据，返回未知
            return "未知"
        finally:
            cursor.close()
            conn.close()
    except Exception as e:
        return f"错误: {str(e)}"



def process_query(user_sfz, user_name):
    """
    处理查询请求，返回结果字典
    """
    try:
        conn = sqlite3.connect('sql/data.db')
        cursor = conn.cursor()
        
        try:
            # 获取星座和元素对应关系
            xz_sx_list = {}
            cursor.execute('SELECT constellation, element FROM constellations')
            for constellation, element in cursor.fetchall():
                xz_sx_list[constellation] = element
            
            # 获取生肖列表
            sx_list = {}
            cursor.execute('SELECT id, name FROM zodiacs')
            for id, name in cursor.fetchall():
                sx_list[id] = name
            
            # 解析身份证信息
            sfz = user_sfz
            region_code = sfz[0:6]
            xzqh = get_region_info(region_code)
            year = sfz[6:10]
            month = sfz[10:12]
            day = sfz[12:14]
            
            # 计算性别
            sex = "男" if int(sfz[16:17]) % 2 != 0 else "女"
            
            # 计算生肖（0-猴, 1-鸡, 2-狗, 3-猪, 4-鼠, 5-牛, 6-虎, 7-兔, 8-龙, 9-蛇, 10-马, 11-羊）
            sx_index = int(year) % 12
            sx = sx_list.get(sx_index, "未知")
            
            # 计算日期数值用于查询星座
            date_num = int(month) * 100 + int(day)

            # 从数据库中查询星座
            cursor.execute('''
                SELECT constellation FROM constellations 
                WHERE (start_date <= end_date AND ? BETWEEN start_date AND end_date) 
                OR (start_date > end_date AND (? >= start_date OR ? <= end_date))
            ''', (date_num, date_num, date_num))
            result = cursor.fetchone()
            xz = result[0] if result else "未知星座"
            xz_sx = xz_sx_list.get(xz, "未知")
            
            # 计算年龄
            age_year = D_DAY.year - int(year)
            if D_DAY.strftime("%m%d") < f"{month}{day}":
                age_year_fl = age_year - 1
            else:
                age_year_fl = age_year
            
            # 构建结果字典
            result_dict = {
                "name": user_name,
                "sfz": sfz,
                "xzqh": xzqh,
                "birthday": f"{int(year)}年{int(month)}月{int(day)}日",
                "sex": sex,
                "sx": sx,
                "xz": xz,
                "xz_sx": xz_sx,
                "xs": f"{age_year}岁",
                "zs": f"{age_year_fl}岁"
            }
            
            return result_dict
        finally:
            cursor.close()
            conn.close()
    except Exception as e:
        # 返回错误信息
        return {
            "error": f"处理查询失败: {str(e)}",
            "name": user_name,
            "sfz": user_sfz
        }

def process_excel(file_content):
    """
    处理Excel文件，返回处理结果
    """
    if not HAS_EXCEL_SUPPORT:
        return None, "系统未安装Excel处理库，请使用CSV文件格式"
    
    try:
        # 尝试使用xlrd读取.xls文件
        is_xls = False
        sheet = None
        
        try:
            workbook = xlrd.open_workbook(file_contents=file_content)
            sheet = workbook.sheet_by_index(0)
            is_xls = True
        except:
            # 尝试使用openpyxl读取.xlsx文件
            try:
                from openpyxl import load_workbook
                workbook = load_workbook(io.BytesIO(file_content))
                sheet = workbook.active
                is_xls = False
            except Exception as e:
                return None, f"无法读取Excel文件：{str(e)}"
        
        if not sheet:
            return None, "无法读取Excel工作表"
        
        # 读取表头
        headers = []
        if is_xls:
            for col in range(sheet.ncols):
                headers.append(str(sheet.cell_value(0, col)).strip())
        else:
            for col in sheet.iter_cols(min_row=1, max_row=1, values_only=True):
                for cell in col:
                    headers.append(str(cell).strip())
        
        # 标准化列名（去除空格，转为小写，去除特殊字符）
        normalized_headers = []
        for header in headers:
            normalized = ''.join(e for e in header if e.isalnum() or e == '_').lower()
            normalized_headers.append(normalized)
        
        # 查找姓名列索引
        name_col_idx = -1
        name_keys = ['name', '姓名', 'xingming', 'xm', 'user', 'username']
        for i, normalized in enumerate(normalized_headers):
            if normalized in name_keys:
                name_col_idx = i
                break
        
        # 查找身份证号列索引
        sfz_col_idx = -1
        sfz_keys = ['sfz', '身份证', '身份证号', 'idcard', 'id', 'shenfenzheng', 'sfzh']
        for i, normalized in enumerate(normalized_headers):
            if normalized in sfz_keys:
                sfz_col_idx = i
                break
        
        if name_col_idx == -1 or sfz_col_idx == -1:
            return None, "Excel文件缺少必要的列：姓名和身份证号"
        
        # 处理每一行数据
        results = []
        start_row = 1  # 跳过表头
        
        if is_xls:
            for row in range(start_row, sheet.nrows):
                try:
                    user_name = str(sheet.cell_value(row, name_col_idx)).strip()
                    user_sfz = str(sheet.cell_value(row, sfz_col_idx)).strip()
                    
                    # 清理身份证号（只保留数字和X）
                    user_sfz = ''.join(c for c in user_sfz if c.isdigit() or c.upper() == 'X')
                    
                    if user_sfz:
                        # 处理查询
                        result = process_query(user_sfz, user_name)
                        results.append(result)
                except Exception:
                    # 跳过无效行
                    continue
        else:
            for row in sheet.iter_rows(min_row=start_row + 1, values_only=True):
                try:
                    if len(row) > max(name_col_idx, sfz_col_idx):
                        user_name = str(row[name_col_idx]).strip() if row[name_col_idx] is not None else ''
                        user_sfz = str(row[sfz_col_idx]).strip() if row[sfz_col_idx] is not None else ''
                        
                        # 清理身份证号（只保留数字和X）
                        user_sfz = ''.join(c for c in user_sfz if c.isdigit() or c.upper() == 'X')
                        
                        if user_sfz:
                            # 处理查询
                            result = process_query(user_sfz, user_name)
                            results.append(result)
                except Exception:
                    # 跳过无效行
                    continue
        
        # 生成结果Excel
        if results:
            from openpyxl import Workbook
            wb = Workbook()
            ws = wb.active
            ws.title = "查询结果"
            
            # 写入表头
            output_headers = ['name', 'sfz', 'xzqh', 'birthday', 'sex', 'sx', 'xz', 'xz_sx', 'xs', 'zs']
            for col, header in enumerate(output_headers, 1):
                ws.cell(row=1, column=col, value=header)
            
            # 写入数据
            for row_idx, result in enumerate(results, 2):
                for col_idx, header in enumerate(output_headers, 1):
                    ws.cell(row=row_idx, column=col_idx, value=result.get(header, ''))
            
            # 保存到BytesIO
            output = io.BytesIO()
            wb.save(output)
            output.seek(0)
            return output, None
        else:
            return None, "Excel文件中没有有效的身份证号数据"
    except Exception as e:
        return None, f"处理Excel文件失败：{str(e)}"

def process_csv(file_content):
    """
    处理CSV文件，返回处理结果
    """
    # 尝试不同的编码格式
    encodings = ['utf-8', 'gbk', 'utf-16', 'iso-8859-1', 'utf-8-sig']
    # 尝试不同的分隔符
    delimiters = [',', ';', '\t', '|']
    
    for encoding in encodings:
        for delimiter in delimiters:
            try:
                # 读取CSV文件
                csv_data = io.StringIO(file_content.decode(encoding, errors='replace'))
                reader = csv.DictReader(csv_data, delimiter=delimiter)
                
                # 确保必要的列存在
                if not reader.fieldnames:
                    continue
                
                # 标准化列名（去除空格，转为小写，去除特殊字符）
                normalized_fields = {}
                for field in reader.fieldnames:
                    normalized = ''.join(e for e in field if e.isalnum() or e == '_').lower()
                    normalized_fields[normalized] = field
                
                # 查找姓名列
                name_col = None
                name_keys = ['name', '姓名', 'xingming', 'xm', 'user', 'username']
                for key in name_keys:
                    if key in normalized_fields:
                        name_col = normalized_fields[key]
                        break
                
                # 查找身份证号列
                sfz_col = None
                sfz_keys = ['sfz', '身份证', '身份证号', 'idcard', 'id', 'shenfenzheng', 'sfzh']
                for key in sfz_keys:
                    if key in normalized_fields:
                        sfz_col = normalized_fields[key]
                        break
                
                if not name_col or not sfz_col:
                    continue
                
                # 处理每一行数据
                results = []
                for row in reader:
                    try:
                        user_name = str(row.get(name_col, '')).strip()
                        user_sfz = str(row.get(sfz_col, '')).strip()
                        
                        # 清理身份证号（只保留数字和X）
                        user_sfz = ''.join(c for c in user_sfz if c.isdigit() or c.upper() == 'X')
                        
                        if user_sfz:
                            # 处理查询
                            result = process_query(user_sfz, user_name)
                            results.append(result)
                    except Exception:
                        # 跳过无效行
                        continue
                
                # 生成结果CSV
                if results:
                    output = io.BytesIO()
                    fieldnames = ['name', 'sfz', 'xzqh', 'birthday', 'sex', 'sx', 'xz', 'xz_sx', 'xs', 'zs']
                    writer = csv.DictWriter(output, fieldnames=fieldnames)
                    writer.writeheader()
                    for result in results:
                        writer.writerow(result)
                    output.seek(0)
                    return output, None
                else:
                    return None, "CSV文件中没有有效的身份证号数据"
            except Exception:
                # 尝试下一种组合
                continue
    
    # 所有组合都失败，尝试直接处理原始数据
    try:
        # 尝试按行分割并简单处理
        lines = []
        for encoding in encodings:
            try:
                text = file_content.decode(encoding, errors='replace')
                lines = text.strip().split('\n')
                if len(lines) > 1:
                    break
            except:
                continue
        
        if len(lines) > 1:
            # 假设第一行是表头
            header = lines[0]
            # 尝试不同的分隔符
            for delimiter in delimiters:
                header_fields = [f.strip() for f in header.split(delimiter)]
                if len(header_fields) >= 2:
                    # 尝试找到可能的姓名和身份证号列
                    name_idx = -1
                    sfz_idx = -1
                    
                    for i, field in enumerate(header_fields):
                        normalized = ''.join(e for e in field if e.isalnum() or e == '_').lower()
                        if name_idx == -1 and any(key in normalized for key in ['name', 'xingming', 'xm']):
                            name_idx = i
                        if sfz_idx == -1 and any(key in normalized for key in ['sfz', 'idcard', 'shenfenzheng']):
                            sfz_idx = i
                    
                    # 如果找到合适的列，处理数据
                    if name_idx != -1 and sfz_idx != -1:
                        results = []
                        for line in lines[1:]:
                            if line.strip():
                                try:
                                    fields = [f.strip() for f in line.split(delimiter)]
                                    if len(fields) > max(name_idx, sfz_idx):
                                        user_name = fields[name_idx]
                                        user_sfz = ''.join(c for c in fields[sfz_idx] if c.isdigit() or c.upper() == 'X')
                                        if user_sfz:
                                            result = process_query(user_sfz, user_name)
                                            results.append(result)
                                except Exception:
                                    # 跳过无效行
                                    continue
                        
                        if results:
                            # 生成结果CSV
                            output = io.BytesIO()
                            fieldnames = ['name', 'sfz', 'xzqh', 'birthday', 'sex', 'sx', 'xz', 'xz_sx', 'xs', 'zs']
                            writer = csv.DictWriter(output, fieldnames=fieldnames)
                            writer.writeheader()
                            for result in results:
                                writer.writerow(result)
                            output.seek(0)
                            return output, None
    except Exception:
        pass
    
    # 所有方法都失败
    return None, "无法解析CSV文件，请确保文件包含姓名和身份证号列，并且格式正确。\n提示：可以尝试使用简单的CSV格式，第一行包含'name'和'sfz'列名，用逗号分隔。"

def main(user_sfz, user_name):
    """
    主函数，用于命令行执行
    """
    result = process_query(user_sfz, user_name)
    print(f'''{"==="*10}
    姓名：{result["name"]}
    身份证号：{result["sfz"]}
    行政区：{result["xzqh"]}
    出生日期：{result["birthday"]}
    性别：{result["sex"]}
    属相：{result["sx"]}
    星座：{result["xz"]}
    星座类型：{result["xz_sx"]}
    虚岁：{result["xs"]}
    周岁：{result["zs"]}
    {"==="*10}''')

class RequestHandler(BaseHTTPRequestHandler):
    """
    HTTP请求处理器
    """
    def do_GET(self):
        """
        处理GET请求
        """
        # 解析路径
        if self.path == '/':
            # 返回首页
            self._serve_file('index.html', 'text/html')
        elif self.path == '/style.css':
            # 返回CSS文件
            self._serve_file('css/style.css', 'text/css')
        elif self.path == '/script.js':
            # 返回JavaScript文件
            self._serve_file('js/script.js', 'application/javascript')
        elif self.path == '/favicon.ico':
            # 返回favicon.ico文件
            self._serve_file('image/favicon.ico', 'image/x-icon')
        else:
            # 404错误
            self._send_error(404, 'Not Found')
    
    def _serve_file(self, file_path, content_type):
        """
        提供文件服务
        """
        try:
            # 添加 web/ 前缀，因为前端文件都在 web 目录下
            full_path = f'web/{file_path}'
            self.send_response(200)
            self.send_header('Content-type', content_type)
            self.end_headers()
            with open(full_path, 'rb') as f:
                self.wfile.write(f.read())
        except FileNotFoundError:
            self._send_error(404, 'File Not Found')
        except Exception as e:
            self._send_error(500, f'Internal Server Error: {str(e)}')
    
    def _send_error(self, status_code, message):
        """
        发送错误响应
        """
        self.send_response(status_code)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(f'<html><body><h1>{status_code} {message}</h1></body></html>'.encode('utf-8'))

    def do_POST(self):
        """
        处理POST请求
        """
        # 获取客户端IP地址
        client_ip = self.client_address[0]
        
        # 解析路径
        if self.path == '/batch':
            # 处理批量查询请求
            self._handle_batch_request(client_ip)
        elif self.path == '/excel':
            # 处理Excel上传请求
            self._handle_excel_request(client_ip)
        elif self.path == '/csv':
            # 处理CSV上传请求
            self._handle_csv_request(client_ip)
        else:
            # 处理单个查询请求
            self._handle_single_request(client_ip)
    
    def _handle_batch_request(self, client_ip):
        """
        处理批量查询请求
        """
        try:
            # 获取请求体长度
            content_length = int(self.headers['Content-Length'])
            # 读取请求体
            post_data = self.rfile.read(content_length).decode('utf-8')
            # 解析JSON数据
            batch_data = json.loads(post_data)
            
            # 验证批量处理数量限制
            is_valid, error_msg = validate_batch_size(batch_data)
            if not is_valid:
                self._send_json_error(400, error_msg)
                return
            
            # 处理批量查询
            results = []
            for item in batch_data:
                user_name = item.get('name', '')
                user_sfz = item.get('sfz', '')
                # 处理查询
                result = process_query(user_sfz, user_name)
                results.append(result)
            # 返回JSON结果
            self._send_json_response(200, results)
        except json.JSONDecodeError:
            # 返回错误信息
            self._send_json_error(400, '无效的JSON格式')
        except Exception as e:
            self._send_json_error(500, f'处理批量查询失败: {str(e)}')
    
    def _handle_excel_request(self, client_ip):
        """
        处理Excel上传请求
        """
        # 检查Content-Type
        content_type = self.headers.get('Content-Type', '')
        if not content_type.startswith('multipart/form-data'):
            self._send_json_error(400, '无效的Content-Type，需要multipart/form-data')
            return
        
        # 解析multipart/form-data
        try:
            boundary = content_type.split('boundary=')[1].encode('utf-8')
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            # 分割parts
            parts = post_data.split(boundary)
            
            # 查找文件部分和web预览参数
            file_content = None
            web_preview = False
            
            for part in parts:
                if b'filename=' in part:
                    # 提取文件内容
                    file_part = part.split(b'\r\n\r\n')[1]
                    file_content = file_part.rstrip(b'\r\n--')
                elif b'name="webPreview"' in part:
                    # 提取web预览参数
                    try:
                        preview_part = part.split(b'\r\n\r\n')[1]
                        preview_value = preview_part.rstrip(b'\r\n--').decode('utf-8').strip()
                        web_preview = (preview_value.lower() == 'true')
                    except:
                        pass
            
            if not file_content:
                self._send_json_error(400, '未找到上传的文件')
                return
            
            # 处理Excel文件
            import io
            from openpyxl import load_workbook, Workbook
            
            # 尝试使用xlrd读取.xls文件
            is_xls = False
            sheet = None
            
            try:
                import xlrd
                workbook = xlrd.open_workbook(file_contents=file_content)
                sheet = workbook.sheet_by_index(0)
                is_xls = True
            except:
                # 尝试使用openpyxl读取.xlsx文件
                try:
                    workbook = load_workbook(io.BytesIO(file_content))
                    sheet = workbook.active
                    is_xls = False
                except Exception as e:
                    self._send_json_error(400, f'无法读取Excel文件：{str(e)}')
                    return
            
            if not sheet:
                self._send_json_error(400, '无法读取Excel工作表')
                return
            
            # 读取表头
            headers = []
            if is_xls:
                for col in range(sheet.ncols):
                    headers.append(str(sheet.cell_value(0, col)).strip())
            else:
                for col in sheet.iter_cols(min_row=1, max_row=1, values_only=True):
                    for cell in col:
                        headers.append(str(cell).strip())
            
            # 标准化列名（去除空格，转为小写，去除特殊字符）
            normalized_headers = []
            for header in headers:
                normalized = ''.join(e for e in header if e.isalnum() or e == '_').lower()
                normalized_headers.append(normalized)
            
            # 查找姓名列索引
            name_col_idx = -1
            name_keys = ['name', '姓名', 'xingming', 'xm', 'user', 'username']
            for i, normalized in enumerate(normalized_headers):
                if normalized in name_keys:
                    name_col_idx = i
                    break
            
            # 查找身份证号列索引
            sfz_col_idx = -1
            sfz_keys = ['sfz', '身份证', '身份证号', 'idcard', 'id', 'shenfenzheng', 'sfzh']
            for i, normalized in enumerate(normalized_headers):
                if normalized in sfz_keys:
                    sfz_col_idx = i
                    break
            
            if name_col_idx == -1 or sfz_col_idx == -1:
                self._send_json_error(400, 'Excel文件缺少必要的列：姓名和身份证号')
                return
            
            # 处理每一行数据
            results = []
            start_row = 1  # 跳过表头
            
            if is_xls:
                for row in range(start_row, sheet.nrows):
                    try:
                        user_name = str(sheet.cell_value(row, name_col_idx)).strip()
                        user_sfz = str(sheet.cell_value(row, sfz_col_idx)).strip()
                        
                        # 清理身份证号（只保留数字和X）
                        user_sfz = ''.join(c for c in user_sfz if c.isdigit() or c.upper() == 'X')
                        
                        if user_sfz:
                            # 处理查询
                            result = process_query(user_sfz, user_name)
                            results.append(result)
                    except Exception:
                        # 跳过无效行
                        continue
            else:
                for row in sheet.iter_rows(min_row=start_row + 1, values_only=True):
                    try:
                        if len(row) > max(name_col_idx, sfz_col_idx):
                            user_name = str(row[name_col_idx]).strip() if row[name_col_idx] is not None else ''
                            user_sfz = str(row[sfz_col_idx]).strip() if row[sfz_col_idx] is not None else ''
                            
                            # 清理身份证号（只保留数字和X）
                            user_sfz = ''.join(c for c in user_sfz if c.isdigit() or c.upper() == 'X')
                            
                            if user_sfz:
                                # 处理查询
                                result = process_query(user_sfz, user_name)
                                results.append(result)
                    except Exception:
                        # 跳过无效行
                        continue
            
            if not results:
                self._send_json_error(400, 'Excel文件中没有有效的身份证号数据')
                return
            
            # 根据web_preview参数决定返回格式
            if web_preview:
                # 返回JSON结果
                self._send_json_response(200, results)
            else:
                # 生成结果Excel
                try:
                    wb = Workbook()
                    ws = wb.active
                    ws.title = "查询结果"
                    
                    # 写入表头
                    output_headers = ['name', 'sfz', 'xzqh', 'birthday', 'sex', 'sx', 'xz', 'xz_sx', 'xs', 'zs']
                    for col, header in enumerate(output_headers, 1):
                        ws.cell(row=1, column=col, value=header)
                    
                    # 写入数据
                    for row_idx, result in enumerate(results, 2):
                        for col_idx, header in enumerate(output_headers, 1):
                            value = result.get(header, '')
                            # 确保值是字符串类型
                            ws.cell(row=row_idx, column=col_idx, value=str(value))
                    
                    # 保存到BytesIO
                    output = io.BytesIO()
                    wb.save(output)
                    output.seek(0)
                    
                    # 返回Excel文件
                    self.send_response(200)
                    self.send_header('Content-type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                    self.send_header('Content-Disposition', 'attachment; filename="查询结果.xlsx"')
                    self.end_headers()
                    self.wfile.write(output.getvalue())
                except Exception as e:
                    # 如果Excel生成失败，返回JSON结果
                    self._send_json_response(200, results)
        except Exception as e:
            self._send_json_error(500, f'处理Excel文件失败: {str(e)}')
    
    def _handle_csv_request(self, client_ip):
        """
        处理CSV上传请求
        """
        # 检查Content-Type
        content_type = self.headers.get('Content-Type', '')
        if not content_type.startswith('multipart/form-data'):
            self._send_json_error(400, '无效的Content-Type，需要multipart/form-data')
            return
        
        # 解析multipart/form-data
        try:
            boundary = content_type.split('boundary=')[1].encode('utf-8')
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            # 查找文件部分
            parts = post_data.split(boundary)
            file_content = None
            
            for part in parts:
                if b'filename=' in part:
                    # 提取文件内容
                    file_part = part.split(b'\r\n\r\n')[1]
                    file_content = file_part.rstrip(b'\r\n--')
                    break
            
            if not file_content:
                self._send_json_error(400, '未找到上传的文件')
                return
            
            # 处理CSV文件
            result_file, error = process_csv(file_content)
            if error:
                self._send_json_error(400, error)
                return
            
            # 返回CSV文件
            self.send_response(200)
            self.send_header('Content-type', 'text/csv')
            self.send_header('Content-Disposition', 'attachment; filename="查询结果.csv"')
            self.end_headers()
            self.wfile.write(result_file.getvalue())
        except Exception as e:
            self._send_json_error(500, f'处理CSV文件失败: {str(e)}')
    
    def _handle_single_request(self, client_ip):
        """
        处理单个查询请求
        """
        try:
            # 获取请求体长度
            content_length = int(self.headers['Content-Length'])
            # 读取请求体
            post_data = self.rfile.read(content_length).decode('utf-8')
            # 解析表单数据
            form_data = urllib.parse.parse_qs(post_data)
            
            # 获取参数
            user_name = form_data.get('name', [''])[0]
            user_sfz = form_data.get('sfz', [''])[0]
            
            # 处理查询
            result = process_query(user_sfz, user_name)
            
            # 返回JSON结果
            self._send_json_response(200, result)
        except Exception as e:
            self._send_json_error(500, f'处理查询失败: {str(e)}')
    
    def _send_json_response(self, status_code, data):
        """
        发送JSON响应
        """
        self.send_response(status_code)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))
    
    def _send_json_error(self, status_code, message):
        """
        发送JSON错误响应
        """
        self.send_response(status_code)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({'error': message}).encode('utf-8'))

from socketserver import ThreadingMixIn

# 多线程HTTP服务器类
class ThreadingHTTPServer(ThreadingMixIn, HTTPServer):
    """
    多线程HTTP服务器，支持并发处理多个请求
    """
    # 设置线程池大小
    daemon_threads = True

if __name__ == '__main__':
    # 显示法律声明
    show_legal_notice()
    
    # 启动多线程Web服务器
    try:
        # 修改为仅监听本地接口，提高安全性
        server_address = ('127.0.0.1', SERVER_PORT)
        # 使用多线程服务器
        httpd = ThreadingHTTPServer(server_address, RequestHandler)
        print(f'多线程Web服务器已启动，访问 http://localhost:{SERVER_PORT}')
        print('支持并发处理多个请求')
        print('注意：服务器仅监听本地接口（127.0.0.1），外部网络无法直接访问')
        url = f'http://localhost:{SERVER_PORT}'
        webbrowser.open(url)
        print('按 Ctrl+C 停止服务器')
        httpd.serve_forever()
    except KeyboardInterrupt:
        print('\n服务器已停止')
        httpd.shutdown()
    except Exception as e:
        print(f"服务器启动失败: {e}")
