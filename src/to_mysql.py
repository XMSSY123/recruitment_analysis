import pandas as pd
import pymysql
import re

# 读洗好的数据
df = pd.read_csv('data/jobs_cleaned.csv')
print(f"读取数据: {len(df)} 行")

# 重新算月薪，和ml_model里一样的逻辑
def clean_salary(salary_str):
    if pd.isna(salary_str) or '面议' in str(salary_str):
        return None
    text = str(salary_str).strip().replace(',', '')
    match = re.search(r'([\d.]+)-?([\d.]+)?', text)
    if not match:
        return None
    low = float(match.group(1))
    high = float(match.group(2)) if match.group(2) else low
    mid = (low + high) / 2
    if '千/月' in text:
        return mid
    elif '万/月' in text:
        return mid * 10
    elif '万/年' in text:
        return (mid * 10) / 12
    elif '千/年' in text:
        return mid / 12
    elif '元/月' in text or '元/天' in text:
        return mid / 1000
    else:
        return mid

df['月薪(千元)'] = df['薪资'].apply(clean_salary)

# 去掉月薪为空的行，只入库有数的
df_sql = df[df['月薪(千元)'].notna()].copy()
print(f"有效数据: {len(df_sql)} 行")

# 连接MySQL
conn = pymysql.connect(
    host='127.0.0.1',
    user='root',
    password='你的MySQL密码',
    charset='utf8mb4'
)
cursor = conn.cursor()

# 建数据库，如果已存在就跳过
cursor.execute("CREATE DATABASE IF NOT EXISTS recruitment_db DEFAULT CHARSET utf8mb4")
cursor.execute("USE recruitment_db")

# 建两张表：公司表和岗位表，用company_id关联
# 公司表：每个公司一行，避免重复存公司信息
cursor.execute("""
    CREATE TABLE IF NOT EXISTS companies (
        company_id INT AUTO_INCREMENT PRIMARY KEY,
        company_name VARCHAR(200) NOT NULL UNIQUE,
        company_type VARCHAR(50),
        company_size VARCHAR(50),
        industry VARCHAR(100)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
""")

# 岗位表：外键关联公司表
cursor.execute("""
    CREATE TABLE IF NOT EXISTS jobs (
        job_id INT AUTO_INCREMENT PRIMARY KEY,
        job_title VARCHAR(200),
        city VARCHAR(50),
        salary_text VARCHAR(100),
        salary_monthly DECIMAL(8,2),
        experience_required VARCHAR(50),
        education_required VARCHAR(50),
        headcount VARCHAR(20),
        job_description TEXT,
        company_id INT,
        FOREIGN KEY (company_id) REFERENCES companies(company_id),
        INDEX idx_city (city),
        INDEX idx_salary (salary_monthly),
        INDEX idx_experience (experience_required),
        INDEX idx_education (education_required),
        INDEX idx_company_id (company_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
""")
print("数据表创建完成")

# 公司维度去重，每个公司只插一次
companies_df = df_sql[['公司', '公司性质', '公司规模', '行业']].drop_duplicates(subset=['公司'])
print(f"去重后公司数量: {len(companies_df)}")

# 先建个空字典，放公司名对应公司id，后面岗位表要用
company_id_map = {}

# 插入公司，用INSERT IGNORE避免重复时报错
for i, row in companies_df.iterrows():
    company_name = str(row['公司'])
    company_type = str(row['公司性质']) if pd.notna(row['公司性质']) else ''
    company_size = str(row['公司规模']) if pd.notna(row['公司规模']) else ''
    industry = str(row['行业']) if pd.notna(row['行业']) else ''

    cursor.execute(
        "INSERT IGNORE INTO companies (company_name, company_type, company_size, industry) VALUES (%s, %s, %s, %s)",
        (company_name, company_type, company_size, industry)
    )
    company_id_map[company_name] = None

conn.commit()
print("公司表导入完成")

# 回查公司id，因为INSERT IGNORE跳过的行拿不到自增id
cursor.execute("SELECT company_id, company_name FROM companies")
for company_id, company_name in cursor.fetchall():
    company_id_map[company_name] = company_id

print("company_id 映射完成")

# 准备岗位数据，把公司名换成公司id
jobs_data = []
for _, row in df_sql.iterrows():
    company_name = str(row['公司'])
    company_id = company_id_map.get(company_name)

    if company_id is None:
        continue

    jobs_data.append((
        str(row['岗位名称']),
        str(row['城市']) if pd.notna(row['城市']) else '',
        str(row['薪资']) if pd.notna(row['薪资']) else '',
        round(float(row['月薪(千元)']), 2) if pd.notna(row['月薪(千元)']) else None,
        str(row['经验要求']) if pd.notna(row['经验要求']) else '',
        str(row['学历要求']) if pd.notna(row['学历要求']) else '',
        str(row['招聘人数']) if pd.notna(row['招聘人数']) else '',
        str(row['岗位描述']) if pd.notna(row['岗位描述']) else '',
        company_id
    ))

print(f"待导入岗位数据: {len(jobs_data)} 条")

# 分批插入，一次2000条，防止一次太多
BATCH_SIZE = 2000
for start in range(0, len(jobs_data), BATCH_SIZE):
    batch = jobs_data[start:start + BATCH_SIZE]
    cursor.executemany(
        """INSERT INTO jobs 
           (job_title, city, salary_text, salary_monthly, experience_required, 
            education_required, headcount, job_description, company_id)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        batch
    )
    conn.commit()
    print(f"已导入 {min(start + BATCH_SIZE, len(jobs_data))}/{len(jobs_data)} 条")

print("岗位表导入完成")

# 验证一下，数数两张表多少行
cursor.execute("SELECT COUNT(*) FROM companies")
print(f"\n公司表记录数: {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM jobs")
print(f"岗位表记录数: {cursor.fetchone()[0]}")

# 跑几个分析查询，证明入库成功
# 各城市平均薪资Top5
cursor.execute("""
    SELECT j.city, ROUND(AVG(j.salary_monthly), 2) AS avg_salary
    FROM jobs j
    GROUP BY j.city
    ORDER BY avg_salary DESC
    LIMIT 5
""")
print("\n各城市平均薪资 Top5:")
for city, avg_salary in cursor.fetchall():
    print(f"  {city}: {avg_salary} 千元")

# 各行业岗位数量Top5
cursor.execute("""
    SELECT c.industry, COUNT(*) AS job_count
    FROM jobs j
    JOIN companies c ON j.company_id = c.company_id
    GROUP BY c.industry
    ORDER BY job_count DESC
    LIMIT 5
""")
print("\n各行业岗位数量 Top5:")
for industry, job_count in cursor.fetchall():
    print(f"  {industry}: {job_count}")

# 关连接
cursor.close()
conn.close()
print("\n数据库导入完成！")