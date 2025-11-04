import React, { useState, useEffect } from 'react';
import {
  Box,
  Grid,
  Card,
  CardContent,
  Typography,
  Button,
  Chip,
  LinearProgress,
  Alert,
  Switch,
  FormControlLabel,
} from '@mui/material';
import {
  TrendingUp,
  Work,
  Assignment,
  CheckCircle,
  PlayArrow,
  Pause,
  Speed,
} from '@mui/icons-material';
import { useAuth } from '../contexts/AuthContext';
import axios from 'axios';

interface DashboardStats {
  total_applications: number;
  applications_this_week: number;
  applications_this_month: number;
  success_rate: number;
  interviews_scheduled: number;
  offers_received: number;
}

interface AutoApplyStatus {
  auto_apply_enabled: boolean;
  monitoring_service_running: boolean;
  linkedin_connected: boolean;
  preferences_configured: boolean;
  max_applications_per_day: number;
  max_applications_per_hour: number;
}

const Dashboard: React.FC = () => {
  const { user } = useAuth();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [autoApplyStatus, setAutoApplyStatus] = useState<AutoApplyStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      setLoading(true);
      const [statsResponse, statusResponse] = await Promise.all([
        axios.get('/api/v1/users/me/stats'),
        axios.get('/api/v1/automation/monitoring-status'),
      ]);

      setStats(statsResponse.data);
      setAutoApplyStatus(statusResponse.data);
    } catch (error: any) {
      setError('Failed to load dashboard data');
      console.error('Dashboard error:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleToggleAutoApply = async () => {
    if (!autoApplyStatus) return;

    try {
      if (autoApplyStatus.auto_apply_enabled) {
        await axios.post('/api/v1/automation/stop-monitoring');
      } else {
        await axios.post('/api/v1/automation/start-monitoring');
      }
      
      // Refresh status
      fetchDashboardData();
    } catch (error: any) {
      setError(error.response?.data?.detail || 'Failed to toggle auto-apply');
    }
  };

  const StatCard: React.FC<{
    title: string;
    value: number | string;
    icon: React.ReactNode;
    color: string;
    subtitle?: string;
  }> = ({ title, value, icon, color, subtitle }) => (
    <Card sx={{ height: '100%' }}>
      <CardContent>
        <Box display="flex" alignItems="center" justifyContent="space-between">
          <Box>
            <Typography color="textSecondary" gutterBottom variant="body2">
              {title}
            </Typography>
            <Typography variant="h4" component="div" sx={{ color }}>
              {value}
            </Typography>
            {subtitle && (
              <Typography variant="body2" color="textSecondary">
                {subtitle}
              </Typography>
            )}
          </Box>
          <Box sx={{ color, opacity: 0.7 }}>
            {icon}
          </Box>
        </Box>
      </CardContent>
    </Card>
  );

  if (loading) {
    return (
      <Box>
        <Typography variant="h4" gutterBottom>
          Dashboard
        </Typography>
        <LinearProgress />
      </Box>
    );
  }

  return (
    <Box>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4" gutterBottom>
          Welcome back, {user?.full_name?.split(' ')[0]}!
        </Typography>
        <Chip
          label={autoApplyStatus?.auto_apply_enabled ? 'Auto-Apply Active' : 'Auto-Apply Inactive'}
          color={autoApplyStatus?.auto_apply_enabled ? 'success' : 'default'}
          icon={autoApplyStatus?.auto_apply_enabled ? <PlayArrow /> : <Pause />}
        />
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}

      {/* Auto-Apply Status Card */}
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            Auto-Apply Status
          </Typography>
          
          <Grid container spacing={2} alignItems="center">
            <Grid item xs={12} md={6}>
              <FormControlLabel
                control={
                  <Switch
                    checked={autoApplyStatus?.auto_apply_enabled || false}
                    onChange={handleToggleAutoApply}
                    color="primary"
                  />
                }
                label="Enable Auto-Apply"
              />
            </Grid>
            
            <Grid item xs={12} md={6}>
              <Box display="flex" gap={1} flexWrap="wrap">
                <Chip
                  label={autoApplyStatus?.linkedin_connected ? 'LinkedIn Connected' : 'LinkedIn Not Connected'}
                  color={autoApplyStatus?.linkedin_connected ? 'success' : 'error'}
                  size="small"
                />
                <Chip
                  label={autoApplyStatus?.preferences_configured ? 'Preferences Set' : 'Setup Required'}
                  color={autoApplyStatus?.preferences_configured ? 'success' : 'warning'}
                  size="small"
                />
              </Box>
            </Grid>
          </Grid>

          {autoApplyStatus?.auto_apply_enabled && (
            <Box mt={2}>
              <Typography variant="body2" color="textSecondary">
                Daily Limit: {autoApplyStatus.max_applications_per_day} applications
              </Typography>
              <Typography variant="body2" color="textSecondary">
                Hourly Limit: {autoApplyStatus.max_applications_per_hour} applications
              </Typography>
            </Box>
          )}
        </CardContent>
      </Card>

      {/* Statistics Cards */}
      <Grid container spacing={3} sx={{ mb: 3 }}>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Total Applications"
            value={stats?.total_applications || 0}
            icon={<Assignment sx={{ fontSize: 40 }} />}
            color="#1976d2"
          />
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="This Week"
            value={stats?.applications_this_week || 0}
            icon={<TrendingUp sx={{ fontSize: 40 }} />}
            color="#2e7d32"
            subtitle="applications"
          />
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Success Rate"
            value={`${stats?.success_rate || 0}%`}
            icon={<CheckCircle sx={{ fontSize: 40 }} />}
            color="#ed6c02"
          />
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Interviews"
            value={stats?.interviews_scheduled || 0}
            icon={<Work sx={{ fontSize: 40 }} />}
            color="#9c27b0"
            subtitle="scheduled"
          />
        </Grid>
      </Grid>

      {/* Quick Actions */}
      <Grid container spacing={3}>
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Quick Actions
              </Typography>
              <Box display="flex" flexDirection="column" gap={2}>
                <Button
                  variant="contained"
                  startIcon={<Work />}
                  href="/jobs"
                  fullWidth
                >
                  Browse Jobs
                </Button>
                <Button
                  variant="outlined"
                  startIcon={<Assignment />}
                  href="/applications"
                  fullWidth
                >
                  View Applications
                </Button>
                <Button
                  variant="outlined"
                  startIcon={<Speed />}
                  href="/settings"
                  fullWidth
                >
                  Configure Settings
                </Button>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Recent Activity
              </Typography>
              <Typography variant="body2" color="textSecondary">
                {stats?.applications_this_month || 0} applications this month
              </Typography>
              <Typography variant="body2" color="textSecondary">
                {stats?.offers_received || 0} offers received
              </Typography>
              <Typography variant="body2" color="textSecondary">
                {stats?.interviews_scheduled || 0} interviews scheduled
              </Typography>
              
              {(!stats?.total_applications || stats.total_applications === 0) && (
                <Alert severity="info" sx={{ mt: 2 }}>
                  Get started by uploading your resume and configuring your job preferences!
                </Alert>
              )}
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

export default Dashboard;
