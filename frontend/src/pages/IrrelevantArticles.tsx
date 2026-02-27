import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
    Box, Card, CardContent, Typography, Chip, Stack,
    Skeleton,
} from "@mui/material";
import { getArticles } from "../api/client";

interface Article {
    id: number;
    title: string;
    summary: string;
    severity: string;
    risk_level: string;
    source_name: string;
    published_at: string;
    review_status: string | null;
}

const riskColors: Record<string, "error" | "warning" | "info" | "success" | "default"> = {
    Critical: "error", High: "warning", Medium: "info", Low: "success",
};

export default function IrrelevantArticles() {
    const navigate = useNavigate();
    const [articles, setArticles] = useState<Article[]>([]);
    const [loading, setLoading] = useState(true);
    const [totalCount, setTotalCount] = useState(0);

    useEffect(() => {
        setLoading(true);
        getArticles({ status: "irrelevant" })
            .then((r) => {
                setArticles(r.data.results || r.data || []);
                setTotalCount(r.data.count || 0);
            })
            .catch(console.error)
            .finally(() => setLoading(false));
    }, []);

    return (
        <Box>
            <Box sx={{ mb: 2 }}>
                <Typography variant="h5" sx={{ fontSize: { xs: "1.2rem", sm: "1.5rem" } }}>ดำเนินการแล้ว / ไม่เกี่ยวข้อง</Typography>
                <Typography variant="body2" color="text.secondary">
                    รายการข่าวที่ตรวจสอบเสร็จแล้ว ({totalCount} รายการ)
                </Typography>
            </Box>

            {loading ? (
                <Stack spacing={1.5}>
                    {[1, 2, 3, 4, 5].map((i) => <Skeleton key={i} variant="rounded" height={80} />)}
                </Stack>
            ) : articles.length === 0 ? (
                <Card>
                    <CardContent sx={{ textAlign: "center", py: 6 }}>
                        <Typography variant="h6" color="text.disabled">📋 ยังไม่มีรายการที่ดำเนินการแล้ว</Typography>
                        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                            เมื่อตรวจสอบข่าวเสร็จ จะปรากฏที่นี่
                        </Typography>
                    </CardContent>
                </Card>
            ) : (
                <Stack spacing={1.5}>
                    {articles.map((a) => (
                        <Card
                            key={a.id}
                            sx={{ cursor: "pointer", opacity: 0.7, "&:hover": { opacity: 1, borderColor: "primary.main" }, transition: "all 0.2s" }}
                            onClick={() => navigate(`/articles/${a.id}`)}
                        >
                            <CardContent sx={{ py: 1.5, px: { xs: 1.5, sm: 2 } }}>
                                <Box sx={{ display: "flex", flexDirection: { xs: "column", sm: "row" }, justifyContent: "space-between", alignItems: { xs: "stretch", sm: "flex-start" }, gap: 1 }}>
                                    <Box sx={{ flex: 1, minWidth: 0 }}>
                                        <Typography variant="subtitle2">{a.title}</Typography>
                                        <Typography variant="caption" color="text.secondary">
                                            {a.published_at?.slice(0, 16) || ""} • {a.source_name}
                                        </Typography>
                                    </Box>
                                    <Stack direction={{ xs: "row", sm: "column" }} spacing={0.5} alignItems={{ xs: "flex-start", sm: "flex-end" }} sx={{ flexShrink: 0 }}>
                                        <Chip label="ดำเนินการแล้ว" size="small" color="success" variant="outlined" />
                                        {a.risk_level && (
                                            <Chip label={a.risk_level} size="small" color={riskColors[a.risk_level] || "default"} />
                                        )}
                                    </Stack>
                                </Box>
                            </CardContent>
                        </Card>
                    ))}
                </Stack>
            )}
        </Box>
    );
}
