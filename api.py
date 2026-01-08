import asyncio
from typing import Any, Dict, List, Optional

from fastapi import FastAPI
from pydantic import BaseModel

from cloudflare import CloudflareSolver, get_chrome_user_agent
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


class CloudflareRequest(BaseModel):
    url: str
    timeout: float = 30
    proxy: Optional[str] = None
    user_agent: Optional[str] = None
    disable_http2: bool = False
    disable_http3: bool = False
    headless: bool = True
    all_cookies: bool = False


class CloudflareResponse(BaseModel):
    status: str
    cf_clearance: Optional[str] = None
    cookies: Optional[List[Dict[str, Any]]] = None
    cookie_string: Optional[str] = None
    user_agent: Optional[str] = None
    message: Optional[str] = None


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


@app.post("/cloudflare", response_model=CloudflareResponse)
async def solve_cloudflare(request: CloudflareRequest):
    """
    Cloudflare 挑战求解
    
    - **url**: 需要解决 Cloudflare 挑战的 URL
    - **timeout**: 超时时间（秒），默认 30
    - **proxy**: 代理服务器 URL（可选）
    - **user_agent**: 用户代理字符串（可选）
    - **disable_http2**: 禁用 HTTP/2（默认 False）
    - **disable_http3**: 禁用 HTTP/3（默认 False）
    - **headless**: 无头模式（默认 True）
    - **all_cookies**: 返回所有 Cookie（默认 False，只返回 cf_clearance）
    """
    try:
        user_agent = get_chrome_user_agent() if request.user_agent is None else request.user_agent

        async with CloudflareSolver(
            user_agent=user_agent,
            timeout=request.timeout,
            http2=not request.disable_http2,
            http3=not request.disable_http3,
            headless=request.headless,
            proxy=request.proxy,
        ) as solver:
            await solver.driver.get(request.url)

            all_cookies = await solver.get_cookies()
            clearance_cookie = solver.extract_clearance_cookie(all_cookies)

            if clearance_cookie is None:
                await solver.set_user_agent_metadata(await solver.get_user_agent())
                challenge_platform = await solver.detect_challenge()

                if challenge_platform is None:
                    return CloudflareResponse(
                        status="error",
                        message="No Cloudflare challenge detected."
                    )

                try:
                    await solver.solve_challenge()
                except asyncio.TimeoutError:
                    pass

                all_cookies = await solver.get_cookies()
                clearance_cookie = solver.extract_clearance_cookie(all_cookies)

            user_agent = await solver.get_user_agent()

        if clearance_cookie is None:
            return CloudflareResponse(
                status="error",
                message="Failed to retrieve a Cloudflare clearance cookie."
            )

        cookie_string = "; ".join(
            f'{cookie["name"]}={cookie["value"]}' for cookie in all_cookies
        )

        return CloudflareResponse(
            status="success",
            cf_clearance=clearance_cookie["value"],
            cookies=all_cookies if request.all_cookies else None,
            cookie_string=cookie_string if request.all_cookies else f'cf_clearance={clearance_cookie["value"]}',
            user_agent=user_agent,
        )
    except Exception as e:
        return CloudflareResponse(
            status="error",
            message=str(e)
        )


@app.get("/")
async def root():
    return {
        "message": "Geetest & Cloudflare API",
        "endpoints": {
            "geetest": "/crack",
            "cloudflare": "/cloudflare"
        }
    }


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=29997)

