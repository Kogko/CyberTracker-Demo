import { Box, Typography, Button } from "@mui/material";
import { useNavigate } from "react-router-dom";

export default function NotFound() {
    const navigate = useNavigate();
    return (
        <Box sx={{ textAlign: "center", py: 10 }}>
            <Typography variant="h2" color="text.disabled" fontWeight={700}>404</Typography>
            <Typography variant="h6" color="text.secondary" sx={{ mt: 1 }}>ไม่พบหน้านี้</Typography>
            <Button variant="outlined" onClick={() => navigate("/")} sx={{ mt: 3 }}>
                กลับหน้าหลัก
            </Button>
        </Box>
    );
}
