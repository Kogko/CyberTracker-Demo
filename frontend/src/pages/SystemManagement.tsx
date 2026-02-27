import { useEffect, useState } from "react";
import {
    Box, Card, CardContent, Typography, Button, TextField,
    IconButton, Stack, Dialog, DialogTitle, DialogContent,
    DialogActions, Chip, Skeleton, Snackbar, Alert,
    CircularProgress,
} from "@mui/material";
import EditIcon from "@mui/icons-material/Edit";
import DeleteIcon from "@mui/icons-material/Delete";
import AddIcon from "@mui/icons-material/Add";
import DevicesIcon from "@mui/icons-material/Devices";
import { getSystems, createSystem, updateSystem, deleteSystem, reanalyzeArticles } from "../api/client";

interface SystemItem {
    id: number;
    name: string;
    description: string;
    article_count: number;
}

export default function SystemManagement() {
    const [systems, setSystems] = useState<SystemItem[]>([]);
    const [loading, setLoading] = useState(true);
    const [dialogOpen, setDialogOpen] = useState(false);
    const [editSystem, setEditSystem] = useState<SystemItem | null>(null);
    const [form, setForm] = useState({ name: "", description: "" });
    const [deleteTarget, setDeleteTarget] = useState<SystemItem | null>(null);
    const [analyzing, setAnalyzing] = useState(false);
    const [snackbar, setSnackbar] = useState<{ open: boolean; message: string; severity: "success" | "error" }>({ open: false, message: "", severity: "success" });

    const fetchSystems = () => {
        setLoading(true);
        getSystems()
            .then((r) => setSystems(r.data.results || r.data || []))
            .catch(console.error)
            .finally(() => setLoading(false));
    };

    useEffect(() => { fetchSystems(); }, []);

    const openCreate = () => {
        setEditSystem(null);
        setForm({ name: "", description: "" });
        setDialogOpen(true);
    };

    const openEdit = (s: SystemItem) => {
        setEditSystem(s);
        setForm({ name: s.name, description: s.description });
        setDialogOpen(true);
    };

    const handleSave = async () => {
        try {
            if (editSystem) {
                await updateSystem(editSystem.id, form);
            } else {
                await createSystem(form);
            }
            setDialogOpen(false);
            fetchSystems();
        } catch (e) {
            console.error(e);
        }
    };

    const handleDelete = async () => {
        if (!deleteTarget) return;
        try {
            await deleteSystem(deleteTarget.id);
            fetchSystems();
        } catch (e) {
            console.error(e);
        }
        setDeleteTarget(null);
    };

    return (
        <Box>
            <Box sx={{ display: "flex", flexDirection: { xs: "column", sm: "row" }, justifyContent: "space-between", alignItems: { xs: "stretch", sm: "center" }, gap: 1, mb: 2 }}>
                <Box>
                    <Typography variant="h5" sx={{ fontSize: { xs: "1.2rem", sm: "1.5rem" } }}>จัดการระบบ</Typography>
                    <Typography variant="body2" color="text.secondary">เพิ่มและจัดการระบบที่ต้องเฝ้าระวังภัยคุกคาม</Typography>
                </Box>
                <Button variant="contained" startIcon={<AddIcon />} onClick={openCreate} sx={{ alignSelf: { xs: "stretch", sm: "center" } }}>เพิ่มระบบ</Button>
                <Button
                    variant="outlined"
                    onClick={async () => {
                        setAnalyzing(true);
                        try {
                            const res = await reanalyzeArticles(30);
                            setSnackbar({ open: true, message: res.data.message || "วิเคราะห์สำเร็จ", severity: "success" });
                            fetchSystems();
                        } catch (e) {
                            setSnackbar({ open: true, message: "เกิดข้อผิดพลาดในการวิเคราะห์", severity: "error" });
                        }
                        setAnalyzing(false);
                    }}
                    disabled={analyzing}
                    startIcon={analyzing ? <CircularProgress size={16} /> : null}
                    sx={{ alignSelf: { xs: "stretch", sm: "center" } }}
                >
                    {analyzing ? "กำลังวิเคราะห์..." : "🤖 AI วิเคราะห์ใหม่"}
                </Button>
            </Box>

            {loading ? (
                <Stack spacing={1.5}>
                    {[1, 2, 3].map((i) => <Skeleton key={i} variant="rounded" height={80} />)}
                </Stack>
            ) : systems.length === 0 ? (
                <Card>
                    <CardContent sx={{ textAlign: "center", py: 6 }}>
                        <DevicesIcon sx={{ fontSize: 48, color: "text.disabled", mb: 1 }} />
                        <Typography variant="h6" color="text.disabled">ยังไม่มีระบบ</Typography>
                        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                            กดปุ่ม "เพิ่มระบบ" เพื่อเริ่มเฝ้าระวัง
                        </Typography>
                    </CardContent>
                </Card>
            ) : (
                <Stack spacing={1.5}>
                    {systems.map((s) => (
                        <Card key={s.id}>
                            <CardContent sx={{ py: 1.5, px: { xs: 1.5, sm: 2 } }}>
                                <Box sx={{ display: "flex", alignItems: "center", gap: 1.5 }}>
                                    <DevicesIcon sx={{ color: "primary.main", fontSize: 22 }} />
                                    <Box sx={{ flex: 1 }}>
                                        <Typography variant="subtitle2">{s.name}</Typography>
                                        {s.description && (
                                            <Typography variant="caption" color="text.secondary">{s.description}</Typography>
                                        )}
                                    </Box>
                                    <Chip label={`${s.article_count} ข่าว`} size="small" variant="outlined" />
                                    <IconButton size="small" onClick={() => openEdit(s)}><EditIcon fontSize="small" /></IconButton>
                                    <IconButton size="small" color="error" onClick={() => setDeleteTarget(s)}>
                                        <DeleteIcon fontSize="small" />
                                    </IconButton>
                                </Box>
                            </CardContent>
                        </Card>
                    ))}
                </Stack>
            )}

            {/* Create / Edit Dialog */}
            <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} maxWidth="xs" fullWidth>
                <DialogTitle>{editSystem ? "แก้ไขระบบ" : "เพิ่มระบบใหม่"}</DialogTitle>
                <DialogContent>
                    <TextField
                        fullWidth label="ชื่อระบบ" value={form.name}
                        onChange={(e) => setForm({ ...form, name: e.target.value })}
                        sx={{ mt: 1, mb: 2 }}
                    />
                    <TextField
                        fullWidth label="รายละเอียด (ไม่จำเป็น)" value={form.description}
                        onChange={(e) => setForm({ ...form, description: e.target.value })}
                        multiline rows={2}
                    />
                </DialogContent>
                <DialogActions>
                    <Button onClick={() => setDialogOpen(false)}>ยกเลิก</Button>
                    <Button variant="contained" onClick={handleSave} disabled={!form.name}>บันทึก</Button>
                </DialogActions>
            </Dialog>

            {/* Delete Confirmation Dialog */}
            <Dialog open={!!deleteTarget} onClose={() => setDeleteTarget(null)} maxWidth="xs">
                <DialogTitle>ยืนยันการลบ</DialogTitle>
                <DialogContent>
                    <Typography>
                        ต้องการลบระบบ <strong>"{deleteTarget?.name}"</strong> ใช่หรือไม่?
                    </Typography>
                    {(deleteTarget?.article_count ?? 0) > 0 && (
                        <Typography variant="body2" color="error" sx={{ mt: 1 }}>
                            ⚠️ ระบบนี้เชื่อมกับ {deleteTarget?.article_count} ข่าว — การเชื่อมจะถูกลบด้วย
                        </Typography>
                    )}
                </DialogContent>
                <DialogActions>
                    <Button onClick={() => setDeleteTarget(null)}>ยกเลิก</Button>
                    <Button variant="contained" color="error" onClick={handleDelete}>ลบ</Button>
                </DialogActions>
            </Dialog>

            {/* Snackbar for AI reanalyze result */}
            <Snackbar open={snackbar.open} autoHideDuration={6000} onClose={() => setSnackbar({ ...snackbar, open: false })} anchorOrigin={{ vertical: "bottom", horizontal: "center" }}>
                <Alert onClose={() => setSnackbar({ ...snackbar, open: false })} severity={snackbar.severity} variant="filled">
                    {snackbar.message}
                </Alert>
            </Snackbar>
        </Box>
    );
}

