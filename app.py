from flask import Flask, render_template

app = Flask(__name__)

@app.route('/')
def dashboard():
    # 把图表文件名列表传给HTML页面
    return render_template('dashboard.html')

if __name__ == '__main__':
    app.run(debug=True)
    # app.run(debug=True, host='0.0.0.0', port=5000)