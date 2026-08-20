import pandas as pd
import re
import os

# 1. *****************************************************读数据，原文件没有列名
df = pd.read_excel('data/jobs_comprehensive.xlsx', header=None)

# 2. ******************************************************给每一列起名字，这样后面写代码好找
df.columns = [
    '岗位名称',
    '公司',
    '城市',
    '薪资',
    '发布时间',
    '经验学历',          # 这一列是混合字段，里面有招若干人、3-4年经验、本科这些信息，后面要拆开
    '公司性质',
    '公司规模',
    '行业',
    '岗位描述'
]

print(f"原始数据: {len(df)} 行")

# 3. ****************************************************把经验学历那一列拆开，用正则把有用的部分抠出来

# 从混合字段里提取工作经验，比如3-4年经验、应届生
def extract_experience(text):
    # 从混合字段里提取工作经验，比如3-4年经验、应届生，顺便把格式统一一下
    if pd.isna(text):          # 如果是空的直接返回空
        return ''
    text = str(text)
    
    # 先处理带前导零的范围格式，比如03-4年经验变成3-4年
    # 用正则把两个数字都抠出来，用int()去掉零
    match = re.search(r'(\d+)-(\d+)年经验', text)
    if match:
        low = str(int(match.group(1)))   
        high = str(int(match.group(2)))  
        return f'{low}-{high}年'
    
    # 处理单个年份，比如01年经验
    match = re.search(r'(\d+)年经验', text)
    if match:
        year = int(match.group(1))
        if year <= 1:
            return '1年以下'
        elif year <= 3:
            return '1-3年'
        elif year <= 5:
            return '3-5年'
        else:
            return '5年以上'
    
    # 匹配文字型的，应届生和无需经验单独拎出来
    if '应届生' in text or '在校生' in text:
        return '应届生'
    if '无需经验' in text:
        return '无需经验'
    
    return ''   # 什么都没匹配到就空

# 从混合字段里提取学历，比如本科、硕士
def extract_education(text):
    if pd.isna(text):
        return ''
    text = str(text)
    match = re.search(r'(博士|硕士|本科|大专|中专|高中|学历不限)', text)
    return match.group(0) if match else ''

# 从混合字段里提取招聘人数，比如招5人、招若干人
def extract_headcount(text):
    if pd.isna(text):
        return ''
    text = str(text)
    # 先找具体数字，比如招5人
    match = re.search(r'招(\d+)人', text)
    if match:
        return match.group(1)    # 只要数字部分
    # 再找招若干人这种模糊表述
    if '招若干人' in text:
        return '若干'
    return ''

# 把提取结果存到新列里，apply就是让每一行都跑一遍这个函数
df['经验要求'] = df['经验学历'].apply(extract_experience)
df['学历要求'] = df['经验学历'].apply(extract_education)
df['招聘人数'] = df['经验学历'].apply(extract_headcount)

# 4. ******************************************************************洗城市字段
# 洗城市字段，城市字段有些带英文名或后缀，比如北京 Beijing-朝阳区，只留中文
df['城市'] = df['城市'].apply(lambda x: str(x).split(' ')[0].strip() if pd.notna(x) else '')
# 洗行业字段，如['互联网/电子商务,计算机软件']，需要去掉括号引号，只保留第一个行业
df['行业'] = df['行业'].apply(lambda x: str(x).replace('[', '').replace(']', '').replace("'", '').split(',')[0].strip() if pd.notna(x) else '')

# 5. *****************************************************************过滤关键字段为空的数据
# 岗位名、公司、城市、薪资这四个必须有，少了任何一个这条数据就没啥分析价值了
df = df.dropna(subset=['岗位名称', '公司', '城市', '薪资'])
print(f"过滤缺失后: {len(df)} 行")

# 6. ***********************************************************删掉没用的列
# 发布时间全是46210这种Excel日期序列号，留着没啥用，直接删了
df.drop(columns=['发布时间'], inplace=True)
# 这一列已经拆了，删除
df.drop(columns=['经验学历'], inplace=True)   

# 7. ******************************************************************看看清洗完的数据长什么样
print("\n清洗后前5行")
print(df[['岗位名称', '公司', '城市', '薪资', '经验要求', '学历要求', '公司性质', '行业']].head())

print("\n各列缺失值统计")
print(df.isnull().sum())

print("\n薪资样例 T10")
print(df['薪资'].value_counts().head(10))

print("\n城市分布 T10")
print(df['城市'].value_counts().head(10))

# 8. ******************************************************************保存清洗后的数据，后面分析直接用这个
df.to_csv('data/jobs_cleaned.csv', index=False, encoding='utf-8-sig')
print(f"\n清洗后数据已保存到 data/jobs_cleaned.csv，共 {len(df)} 行")