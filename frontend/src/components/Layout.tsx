import { useState } from "react";
import { Outlet, useNavigate, useLocation } from "react-router-dom";
import {
    Box, Drawer, List, ListItemButton, ListItemIcon, ListItemText,
    Typography, Avatar, IconButton, Divider, AppBar, Toolbar,
} from "@mui/material";
import DashboardIcon from "@mui/icons-material/Dashboard";
import ArticleIcon from "@mui/icons-material/Article";
import FolderIcon from "@mui/icons-material/Folder";
import DevicesIcon from "@mui/icons-material/Devices";
import AssignmentIcon from "@mui/icons-material/Assignment";
import BlockIcon from "@mui/icons-material/Block";
import LogoutIcon from "@mui/icons-material/Logout";
import MenuIcon from "@mui/icons-material/Menu";
import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import DownloadIcon from "@mui/icons-material/Download";
import { logout } from "../api/client";

const DRAWER_WIDTH = 260;

const navItems = [
    { label: "MAIN", divider: true },
    { path: "/", label: "Dashboard", icon: <DashboardIcon fontSize="small" /> },
    { label: "INTELLIGENCE", divider: true },
    { path: "/articles", label: "ข่าวทั้งหมด", icon: <ArticleIcon fontSize="small" /> },
    { path: "/groups", label: "กลุ่มข่าว", icon: <FolderIcon fontSize="small" /> },
    { path: "/systems", label: "จัดการระบบ", icon: <DevicesIcon fontSize="small" /> },
    { label: "WORKFLOW", divider: true },
    { path: "/queue", label: "รอดำเนินการ", icon: <AssignmentIcon fontSize="small" /> },
    { path: "/done", label: "ดำเนินการแล้ว", icon: <CheckCircleIcon fontSize="small" /> },
    { path: "/irrelevant", label: "ไม่เกี่ยวข้อง", icon: <BlockIcon fontSize="small" /> },
    { label: "REPORT", divider: true },
    { path: "/export", label: "ออกรายงาน", icon: <DownloadIcon fontSize="small" /> },
];

export default function Layout() {
    const navigate = useNavigate();
    const location = useLocation();
    const [mobileOpen, setMobileOpen] = useState(false);

    const handleLogout = async () => {
        await logout();
        navigate("/login");
    };

    const drawerContent = (
        <Box sx={{ display: "flex", flexDirection: "column", height: "100%", py: 1 }}>
            {/* Brand */}
            <Box sx={{ px: 2.5, py: 2, display: "flex", alignItems: "center", gap: 1.5 }}>
                <Box
                    sx={{
                        width: 36, height: 36, borderRadius: "50%",
                        background: "linear-gradient(135deg, #FF8E29, #F54F5F)",
                        display: "flex", alignItems: "center", justifyContent: "center",
                    }}
                >
                    <Typography sx={{ color: "#fff", fontWeight: 700, fontSize: 14 }}>CT</Typography>
                </Box>
                <Typography variant="subtitle1" sx={{ color: "#FF8E29", fontWeight: 700, fontSize: "1.05rem" }}>
                    Cyber Tracker
                </Typography>
            </Box>

            {/* Nav Items */}
            <List sx={{ flex: 1, px: 1 }}>
                {navItems.map((item, idx) =>
                    item.divider ? (
                        <Typography
                            key={idx}
                            variant="caption"
                            sx={{ px: 2, pt: idx > 0 ? 2 : 0.5, pb: 0.5, color: "text.disabled", fontWeight: 700, letterSpacing: 1 }}
                        >
                            {item.label}
                        </Typography>
                    ) : (
                        <ListItemButton
                            key={item.path}
                            selected={location.pathname === item.path}
                            onClick={() => { navigate(item.path!); setMobileOpen(false); }}
                            sx={{
                                borderRadius: 2, mb: 0.3,
                                "&.Mui-selected": {
                                    bgcolor: "rgba(255,142,41,0.12)",
                                    color: "#FF8E29",
                                    "&:hover": { bgcolor: "rgba(255,142,41,0.16)" },
                                    "& .MuiListItemIcon-root": { color: "#FF8E29" },
                                },
                                "&:hover": { bgcolor: "rgba(255,142,41,0.06)" },
                            }}
                        >
                            <ListItemIcon sx={{ minWidth: 36 }}>{item.icon}</ListItemIcon>
                            <ListItemText primary={item.label} primaryTypographyProps={{ fontSize: "0.85rem", fontWeight: 500 }} />
                        </ListItemButton>
                    )
                )}
            </List>

            <Divider />
            {/* Footer */}
            <Box sx={{ px: 2, py: 1.5, display: "flex", alignItems: "center", gap: 1.5 }}>
                <Avatar
                    sx={{
                        width: 34, height: 34,
                        background: "linear-gradient(135deg, #FF8E29, #F54F5F)",
                        fontSize: "0.8rem", fontWeight: 700,
                    }}
                >
                    IT
                </Avatar>
                <Box sx={{ flex: 1 }}>
                    <Typography variant="body2" fontWeight={600}>IT</Typography>
                    <Typography variant="caption" color="text.disabled">Admin</Typography>
                </Box>
                <IconButton size="small" onClick={handleLogout} sx={{ color: "text.disabled" }}>
                    <LogoutIcon fontSize="small" />
                </IconButton>
            </Box>
        </Box>
    );

    return (
        <Box sx={{ display: "flex", minHeight: "100vh", bgcolor: "background.default" }}>
            {/* Sidebar */}
            <Drawer
                variant="permanent"
                sx={{
                    display: { xs: "none", md: "block" },
                    "& .MuiDrawer-paper": {
                        width: DRAWER_WIDTH, boxSizing: "border-box",
                        borderRight: "none", borderRadius: "0 20px 20px 0",
                        boxShadow: "0 0 5px rgba(0,0,0,0.08)",
                    },
                }}
                open
            >
                {drawerContent}
            </Drawer>

            {/* Mobile Drawer */}
            <Drawer
                variant="temporary"
                open={mobileOpen}
                onClose={() => setMobileOpen(false)}
                sx={{
                    display: { xs: "block", md: "none" },
                    "& .MuiDrawer-paper": { width: DRAWER_WIDTH },
                }}
            >
                {drawerContent}
            </Drawer>

            {/* Main */}
            <Box sx={{ flex: 1, display: "flex", flexDirection: "column", ml: { xs: 0, md: `${DRAWER_WIDTH}px` }, minWidth: 0 }}>
                {/* Topbar */}
                <AppBar
                    position="sticky"
                    elevation={0}
                    sx={{
                        bgcolor: "rgba(255,248,242,0.92)",
                        backdropFilter: "blur(16px)",
                        borderBottom: "1px solid #E1E1E1",
                    }}
                >
                    <Toolbar sx={{ gap: 1 }}>
                        <IconButton
                            edge="start"
                            onClick={() => setMobileOpen(true)}
                            sx={{ display: { md: "none" }, color: "text.primary" }}
                        >
                            <MenuIcon />
                        </IconButton>
                        <Typography variant="subtitle1" color="text.primary" sx={{ flex: 1 }}>
                            {navItems.find((n) => n.path === location.pathname)?.label || ""}
                        </Typography>
                    </Toolbar>
                </AppBar>

                {/* Content */}
                <Box sx={{ p: { xs: 1.5, sm: 2, md: 3 }, flex: 1, overflow: "hidden" }}>
                    <Outlet />
                </Box>
            </Box>
        </Box>
    );
}
