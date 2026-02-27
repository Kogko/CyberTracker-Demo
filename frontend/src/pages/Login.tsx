import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Box, Card, CardContent, TextField, Button, Typography, Alert } from "@mui/material";
import { login } from "../api/client";

export default function Login() {
    const navigate = useNavigate();
    const [username, setUsername] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError("");
        setLoading(true);
        try {
            const res = await login(username, password);
            if (res.data.access) {
                navigate("/");
            }
        } catch {
            setError("ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง");
        } finally {
            setLoading(false);
        }
    };

    return (
        <Box
            sx={{
                minHeight: "100vh", bgcolor: "#FFF4EA",
                display: "flex", alignItems: "center", justifyContent: "center",
            }}
        >
            <Card sx={{ width: 400, maxWidth: "90vw" }}>
                <CardContent sx={{ p: 4 }}>
                    <Box sx={{ textAlign: "center", mb: 3 }}>
                        <Box
                            sx={{
                                width: 56, height: 56, borderRadius: "50%", mx: "auto", mb: 2,
                                background: "linear-gradient(135deg, #FF8E29, #F54F5F)",
                                display: "flex", alignItems: "center", justifyContent: "center",
                            }}
                        >
                            <Typography sx={{ color: "#fff", fontWeight: 700, fontSize: 20 }}>CT</Typography>
                        </Box>
                        <Typography variant="h5" fontWeight={700}>Cyber Tracker</Typography>
                        <Typography variant="body2" color="text.secondary">เข้าสู่ระบบเพื่อดำเนินการ</Typography>
                    </Box>

                    {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

                    <form onSubmit={handleSubmit}>
                        <TextField
                            fullWidth label="ชื่อผู้ใช้" value={username}
                            onChange={(e) => setUsername(e.target.value)}
                            sx={{ mb: 2 }} autoFocus
                        />
                        <TextField
                            fullWidth label="รหัสผ่าน" type="password" value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            sx={{ mb: 3 }}
                        />
                        <Button
                            fullWidth type="submit" variant="contained" size="large"
                            disabled={loading || !username || !password}
                        >
                            {loading ? "กำลังเข้าสู่ระบบ..." : "เข้าสู่ระบบ"}
                        </Button>
                    </form>
                </CardContent>
            </Card>
        </Box>
    );
}
