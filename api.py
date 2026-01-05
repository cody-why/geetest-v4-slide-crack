from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from crack import Crack
import uvicorn

app = FastAPI(title="Geetest API", version="1.0.0")


class CrackRequest(BaseModel):
    captcha_id: str
    gcaptcha4_url: str


class CrackResponse(BaseModel):
    status: str
    data: dict = None
    message: str = None


@app.post("/crack", response_model=CrackResponse)
async def crack_geetest(request: CrackRequest):
    """
    滑块验证码
    
    - **captcha_id**: 验证码ID
    - **gcaptcha4_url**: gcaptcha4.js的URL地址
    """
    try:
        # 创建Crack实例
        crack = Crack(request.captcha_id, request.gcaptcha4_url)
        
        # 加载验证码
        crack.load()
        
        # 验证并返回结果
        res = crack.verify()
        
        return res
    except Exception as e:
        return CrackResponse(status="error", message=str(e))


@app.get("/")
async def root():
    return {"message": "Geetest", "docs": "/crack:{captcha_id,gcaptcha4_url}"}


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=29997)

