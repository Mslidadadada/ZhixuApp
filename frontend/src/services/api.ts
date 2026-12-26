// 仅保存接口地址和短期会话令牌；SMTP 授权码、数据库密码只放后端 .env。
import type { Account, Profile } from "../types/domain";
import {
  request,
  getToken,
  setToken,
  clearToken,
  onUnauthorized,
} from "./http";
export { request, getToken, clearToken, onUnauthorized };
export interface Credentials {
  email: string;
  password: string;
}

interface EmailDelivery {
  expiresIn?: number;
  resendAfter: number;
  message: string;
}

export interface PasswordReset extends Credentials {
  verificationCode: string;
}

export interface Registration extends PasswordReset {
  name: string;
}

interface LoginResponse {
  accessToken: string;
  user: Account;
}

async function authenticate(path: string, body: object) {
  const result = await request<LoginResponse>(path, { method: "POST", body });
  if (!result.accessToken || !result.user?.id)
    throw new Error("账号响应不完整，请重试。");
  setToken(result.accessToken);
  return result;
}

export const api = {
  onlineDemo: () => authenticate("/auth/demo", {}),
  sendEmailCode: (email: string) => request<EmailDelivery>("/auth/email-code", { method: "POST", body: { email } }),
  sendPasswordResetCode: (email: string) =>
    request<EmailDelivery>("/auth/password-reset/code", { method: "POST", body: { email } }),
  resetPassword: (body: PasswordReset) => request("/auth/password-reset", { method: "POST", body }),
  register: (body: Registration) => authenticate("/auth/register", body),
  login: (body: Credentials) => authenticate("/auth/login", body),
  me: () => request<Account>("/auth/me"),
  saveProfile: (body: Partial<Profile>) => request<Profile>("/profile", { method: "PATCH", body }),
  logout: async () => {
    try {
      if (getToken()) await request("/auth/logout", { method: "POST" });
    } finally {
      clearToken();
    }
  },
};
