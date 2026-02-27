import { useState } from "react";
import {
    Box, Card, CardContent, Typography, Button, Stack, Chip,
    Divider, TextField, Alert,
} from "@mui/material";
import DownloadIcon from "@mui/icons-material/Download";
import CalendarTodayIcon from "@mui/icons-material/CalendarToday";
import DescriptionIcon from "@mui/icons-material/Description";
import api from "../api/client";

type PeriodType = "1week" | "1month" | "1year" | "custom";

const periodOptions: { value: PeriodType; label: string; desc: string }[] = [
    { value: "1week", label: "1 สัปดาห์", desc: "ข้อมูลย้อนหลัง 7 วัน" },
    { value: "1month", label: "1 เดือน", desc: "ข้อมูลย้อนหลัง 30 วัน" },
    { value: "1year", label: "1 ปี", desc: "ข้อมูลย้อนหลัง 365 วัน" },
    { value: "custom", label: "กำหนดเอง", desc: "เลือกช่วงวันที่" },
];

export default function ExportReport() {
    const [period, setPeriod] = useState<PeriodType>("1month");
    const [dateFrom, setDateFrom] = useState("");
    const [dateTo, setDateTo] = useState("");
    const [loading, setLoading] = useState(false);
    const [success, setSuccess] = useState("");

    const handleExport = async () => {
        setLoading(true);
        setSuccess("");
        try {
            const params: Record<string, string> = {};
            if (period === "custom") {
                if (dateFrom) params.start = dateFrom;
                if (dateTo) params.end = dateTo;
            } else {
                params.period = period;
            }

            const response = await api.get("/export/reviews/", {
                params,
                responseType: "blob",
            });

            // Download the file
            const blob = new Blob([response.data], { type: "text/csv;charset=utf-8-sig" });
            const url = window.URL.createObjectURL(blob);
            const link = document.createElement("a");

            // Extract filename from Content-Disposition header or generate default
            const contentDisposition = response.headers["content-disposition"] || "";
            const filenameMatch = contentDisposition.match(/filename="?(.+?)"?$/);
            link.download = filenameMatch ? filenameMatch[1] : `cyber_report_${new Date().toISOString().slice(0, 10)}.csv`;

            link.href = url;
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            window.URL.revokeObjectURL(url);

            const periodLabel = periodOptions.find((p) => p.value === period)?.label || period;
            setSuccess(`ดาวน์โหลดรายงาน (${periodLabel}) สำเร็จ!`);
        } catch (e) {
            console.error(e);
            setSuccess("เกิดข้อผิดพลาดในการดาวน์โหลด");
        } finally {
            setLoading(false);
        }
    };

    return (
        <Box>
            <Box sx={{ mb: 3 }}>
                <Typography variant="h5" sx={{ fontSize: { xs: "1.2rem", sm: "1.5rem" } }}>
                    📊 ออกรายงาน (Export Report)
                </Typography>
                <Typography variant="body2" color="text.secondary">
                    ส่งออกรายงานสรุปข่าวที่ดำเนินการแล้วและข่าวที่ไม่เกี่ยวข้อง เป็นไฟล์ CSV
                </Typography>
            </Box>

            {/* Period Selection */}
            <Card sx={{ mb: 2 }}>
                <CardContent>
                    <Typography variant="subtitle2" sx={{ mb: 1.5, display: "flex", alignItems: "center", gap: 0.5 }}>
                        <CalendarTodayIcon sx={{ fontSize: 18 }} /> เลือกช่วงเวลา
                    </Typography>

                    <Stack direction="row" spacing={1} flexWrap="wrap" sx={{ mb: 2, gap: 1 }}>
                        {periodOptions.map((opt) => (
                            <Card
                                key={opt.value}
                                onClick={() => setPeriod(opt.value)}
                                sx={{
                                    cursor: "pointer",
                                    minWidth: 140,
                                    border: period === opt.value ? "2px solid" : "1px solid",
                                    borderColor: period === opt.value ? "primary.main" : "divider",
                                    bgcolor: period === opt.value ? "rgba(255,142,41,0.06)" : "transparent",
                                    transition: "all 0.15s",
                                    "&:hover": { borderColor: "primary.main", boxShadow: 1 },
                                }}
                            >
                                <CardContent sx={{ py: 1.5, px: 2, "&:last-child": { pb: 1.5 } }}>
                                    <Typography variant="subtitle2" fontWeight={700}
                                        color={period === opt.value ? "primary" : "text.primary"}
                                    >
                                        {opt.label}
                                    </Typography>
                                    <Typography variant="caption" color="text.secondary">
                                        {opt.desc}
                                    </Typography>
                                </CardContent>
                            </Card>
                        ))}
                    </Stack>

                    {/* Custom date range */}
                    {period === "custom" && (
                        <Stack direction="row" spacing={1} alignItems="center" sx={{ mt: 1 }}>
                            <TextField
                                type="date"
                                size="small"
                                label="วันเริ่มต้น"
                                value={dateFrom}
                                onChange={(e) => setDateFrom(e.target.value)}
                                InputLabelProps={{ shrink: true }}
                                sx={{ width: 180 }}
                            />
                            <Typography variant="caption" color="text.disabled">ถึง</Typography>
                            <TextField
                                type="date"
                                size="small"
                                label="วันสิ้นสุด"
                                value={dateTo}
                                onChange={(e) => setDateTo(e.target.value)}
                                InputLabelProps={{ shrink: true }}
                                sx={{ width: 180 }}
                            />
                        </Stack>
                    )}
                </CardContent>
            </Card>

            {/* Report Content Preview */}
            <Card sx={{ mb: 2 }}>
                <CardContent>
                    <Typography variant="subtitle2" sx={{ mb: 1.5, display: "flex", alignItems: "center", gap: 0.5 }}>
                        <DescriptionIcon sx={{ fontSize: 18 }} /> เนื้อหาในรายงาน
                    </Typography>
                    <Divider sx={{ mb: 1.5 }} />

                    <Stack spacing={1}>
                        <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                            <Chip label="✅" size="small" variant="outlined" sx={{ width: 32 }} />
                            <Box>
                                <Typography variant="body2" fontWeight={600}>ข่าวที่ดำเนินการแล้ว</Typography>
                                <Typography variant="caption" color="text.secondary">
                                    หัวข้อข่าว, แหล่งข่าว, ระดับความเสี่ยง, CVE, ระบบที่เกี่ยวข้อง, กลุ่มข่าว, ผู้ตรวจสอบ, หมายเหตุ
                                </Typography>
                            </Box>
                        </Box>
                        <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                            <Chip label="🚫" size="small" variant="outlined" sx={{ width: 32 }} />
                            <Box>
                                <Typography variant="body2" fontWeight={600}>ข่าวที่ไม่เกี่ยวข้อง</Typography>
                                <Typography variant="caption" color="text.secondary">
                                    หัวข้อข่าว, แหล่งข่าว, ความเสี่ยง, ผู้ตรวจสอบ, เหตุผล
                                </Typography>
                            </Box>
                        </Box>
                        <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                            <Chip label="📊" size="small" variant="outlined" sx={{ width: 32 }} />
                            <Box>
                                <Typography variant="body2" fontWeight={600}>สรุปภาพรวม</Typography>
                                <Typography variant="caption" color="text.secondary">
                                    จำนวนข่าวทั้งหมด, ดำเนินการแล้ว, ไม่เกี่ยวข้อง, รอดำเนินการ
                                </Typography>
                            </Box>
                        </Box>
                    </Stack>
                </CardContent>
            </Card>

            {/* Export Button */}
            <Button
                variant="contained"
                size="large"
                startIcon={<DownloadIcon />}
                onClick={handleExport}
                disabled={loading}
                fullWidth
                sx={{
                    py: 1.5,
                    fontSize: "1rem",
                    fontWeight: 700,
                    borderRadius: 2,
                    background: "linear-gradient(135deg, #FF8E29, #F54F5F)",
                    "&:hover": { background: "linear-gradient(135deg, #e67e22, #e74c3c)" },
                }}
            >
                {loading ? "กำลังสร้างรายงาน..." : "📥 ดาวน์โหลดรายงาน CSV"}
            </Button>

            {success && (
                <Alert severity={success.includes("ผิดพลาด") ? "error" : "success"} sx={{ mt: 2 }}>
                    {success}
                </Alert>
            )}
        </Box>
    );
}
