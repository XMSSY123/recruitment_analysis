import pandas as pd
import numpy as np
import re
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.preprocessing import LabelEncoder

# 读数据，之前洗好的那个csv
df = pd.read_csv('data/jobs_cleaned.csv')
print(f"原始数据: {len(df)} 条")

# 重新算月薪，因为csv里没存月薪(千元)这一列，得从薪资字段再洗一遍
def clean_salary(salary_str):
    # 空的或者写薪资面议的，直接跳过
    if pd.isna(salary_str) or '面议' in str(salary_str):
        return None
    # 去掉逗号，防止 1,000 这种转数字报错
    text = str(salary_str).strip().replace(',', '')
    # 抠出数字，6-8千/月 抠出6和8，1.5万/月 抠出1.5和1.5
    match = re.search(r'([\d.]+)-?([\d.]+)?', text)
    if not match:
        return None
    low = float(match.group(1))
    # 范围取中间值，没范围就高低一样
    high = float(match.group(2)) if match.group(2) else low
    mid = (low + high) / 2
    # 统一转成千/月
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

# 生成月薪列，后面建模就用这列
df['月薪(千元)'] = df['薪资'].apply(clean_salary)
print(f"有效薪资样本: {df['月薪(千元)'].notna().sum()} 条")

# 把月薪为空的去掉，建模只认有数的行
df_model = df[df['月薪(千元)'].notna()].copy()

# 特征工程，就是把文本转数字，不然模型没法算
# 学历是有序的，学历越高数字越大
education_mapping = {
    '学历不限': 0,
    '高中': 1,
    '大专': 2,
    '本科': 3,
    '硕士': 4,
    '博士': 5,
    '统招本科': 3,
    '本科及以上': 3,
    '硕士及以上': 4
}
df_model['学历编码'] = df_model['学历要求'].map(education_mapping).fillna(2)

# 经验也是有序的，数字越大经验越足
exp_mapping = {
    '无需经验': 0,
    '应届生': 0.5,
    '1年以下': 1,
    '1-3年': 2,
    '3-5年': 4,
    '5-7年': 6,
    '8-9年': 8,
    '5年以上': 8
}
df_model['经验编码'] = df_model['经验要求'].map(exp_mapping).fillna(1)

# 公司性质是无序的，用LabelEncoder自动转数字
le_property = LabelEncoder()
df_model['公司性质编码'] = le_property.fit_transform(df_model['公司性质'].astype(str))

# 公司规模是文本，手动转成大致的人数，方便比较
def scale_to_num(scale_text):
    s = str(scale_text)
    if '以上' in s:
        return 10000
    elif '1000' in s:
        return 5000
    elif '500' in s:
        return 500
    elif '150' in s or '150人' in s:
        return 150
    elif '50' in s:
        return 50
    elif '15' in s:
        return 15
    else:
        return 50

df_model['规模编码'] = df_model['公司规模'].apply(scale_to_num)

# 城市太多，只留Top20，其他归为“其他”，再用LabelEncoder转数字
top_cities = df_model['城市'].value_counts().head(20).index.tolist()
df_model['城市简化'] = df_model['城市'].apply(lambda x: x if x in top_cities else '其他')
le_city = LabelEncoder()
df_model['城市编码'] = le_city.fit_transform(df_model['城市简化'])

# 行业同理，只留Top10
top_industries = df_model['行业'].value_counts().head(10).index.tolist()
df_model['行业简化'] = df_model['行业'].apply(lambda x: x if x in top_industries else '其他')
le_industry = LabelEncoder()
df_model['行业编码'] = le_industry.fit_transform(df_model['行业简化'])

# 选定特征列和目标列
feature_columns = ['学历编码', '经验编码', '公司性质编码', '规模编码', '城市编码', '行业编码']
X = df_model[feature_columns]
y = df_model['月薪(千元)']

print(f"\n特征矩阵形状: {X.shape}")
print(f"目标变量形状: {y.shape}")

# 划分训练集测试集，80%训练20%测试
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
print(f"训练集: {X_train.shape[0]} 条, 测试集: {X_test.shape[0]} 条")

# 训练随机森林，100棵树，最大深度10防止过拟合
model = RandomForestRegressor(n_estimators=100, max_depth=10, random_state=42, n_jobs=-1)
model.fit(X_train, y_train)

# 预测测试集，看准不准
y_pred = model.predict(X_test)

# 评估：MAE就是平均误差多少千元，R²越接近1越好
mae = mean_absolute_error(y_test, y_pred)
r2 = r2_score(y_test, y_pred)

print("\n模型评估结果")
print(f"平均绝对误差 (MAE): {mae:.2f} 千元")
print(f"R² 得分: {r2:.4f}")
print(f"测试集平均薪资: {y_test.mean():.2f} 千元")
print(f"模型预测的平均薪资: {y_pred.mean():.2f} 千元")

# 看特征重要性，就是哪些因素对薪资影响最大
feature_importance = pd.DataFrame({
    '特征': feature_columns,
    '重要性': model.feature_importances_
}).sort_values('重要性', ascending=False)

print("\n特征重要性排名")
for idx, row in feature_importance.iterrows():
    print(f"{row['特征']}: {row['重要性']:.4f}")

# 用交叉验证看看模型稳不稳定
scores = cross_val_score(model, X, y, cv=5, scoring='r2')
print(f"\n5折交叉验证 R²: {scores.mean():.4f} (+/- {scores.std():.4f})")