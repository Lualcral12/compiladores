from flask import Flask
#from lexer import lexer
app=Flask(__name__)
@app.route('/',methods=['get','post'])
def index ():
    tokens=[]
    if request.methods='post':
        code=request.form['code']
    try: tokens= lexer(code)