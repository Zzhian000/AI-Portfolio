import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  BriefcaseBusiness,
  ChevronLeft,
  FileSearch,
  Home,
  Layers3,
  LogOut,
  MessageSquareMore,
  Settings,
  UserRound,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { api } from "../../api/client";
import { useMe } from "../../app/auth";
import "./v2-shell.css";

const navItems = [
  { to: "/app", label: "首页", icon: Home, end: true },
  { to: "/app/jd", label: "JD判断", icon: FileSearch },
  { to: "/app/interview", label: "模拟面试", icon: MessageSquareMore },
  { to: "/app/deep-dive", label: "项目深挖", icon: Layers3 },
  { to: "/app/jobs", label: "更多岗位查询", icon: BriefcaseBusiness },
] as const;

function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <Link className="v2-brand" to="/app" aria-label="经问首页">
      <span>问</span>
      {compact ? null : <strong>经问</strong>}
    </Link>
  );
}

export function AppLayout() {
  const me = useMe();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [collapsed, setCollapsed] = useState(
    () => localStorage.getItem("jingwen:sidebar-collapsed") === "true",
  );
  const [accountOpen, setAccountOpen] = useState(false);
  const logout = useMutation({
    mutationFn: api.logout,
    onSuccess: () => {
      queryClient.clear();
      navigate("/login", { replace: true });
    },
  });

  useEffect(() => {
    localStorage.setItem("jingwen:sidebar-collapsed", String(collapsed));
  }, [collapsed]);

  const accountLabel =
    me.data?.user.phone ||
    me.data?.user.email.replace(/@login\.local$/, "") ||
    me.data?.profile?.target_role ||
    "我的账号";

  return (
    <div className={`v2-shell ${collapsed ? "is-collapsed" : ""}`}>
      <aside className="v2-sidebar">
        <div className="v2-sidebar__head">
          <Brand compact={collapsed} />
          <button
            className="v2-sidebar__toggle"
            type="button"
            aria-label={collapsed ? "显示侧边栏" : "隐藏侧边栏"}
            aria-expanded={!collapsed}
            onClick={() => setCollapsed((value) => !value)}
          >
            <ChevronLeft size={18} />
          </button>
        </div>
        <nav aria-label="产品功能">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={"end" in item ? item.end : false}
                title={collapsed ? item.label : undefined}
              >
                <Icon size={20} />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>
        <div className="v2-sidebar__account">
          <button type="button" onClick={() => setAccountOpen((value) => !value)}>
            <span className="v2-avatar"><UserRound size={18} /></span>
            <span className="v2-account-copy">
              <strong>{accountLabel}</strong>
              <small>账号与设置</small>
            </span>
          </button>
          {accountOpen ? (
            <div className="v2-account-menu">
              <Link to="/app/settings" onClick={() => setAccountOpen(false)}>
                <Settings size={16} /> 设置
              </Link>
              <button type="button" onClick={() => logout.mutate()}>
                <LogOut size={16} /> 退出登录
              </button>
            </div>
          ) : null}
        </div>
      </aside>
      <main className="v2-main">
        <Outlet />
      </main>
      <nav className="v2-mobile-nav" aria-label="移动端导航">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink key={item.to} to={item.to} end={"end" in item ? item.end : false}>
              <Icon size={18} />
              <span>{item.label === "更多岗位查询" ? "岗位" : item.label}</span>
            </NavLink>
          );
        })}
      </nav>
    </div>
  );
}
