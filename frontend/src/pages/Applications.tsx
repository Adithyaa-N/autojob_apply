import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Chip,
  Grid,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  IconButton,
  Tooltip,
  Alert,
} from '@mui/material';
import {
  Visibility as ViewIcon,
  Edit as EditIcon,
  Business,
  LocationOn,
  Schedule,
} from '@mui/icons-material';
import axios from 'axios';

interface Application {
  id: number;
  status: string;
  applied_at: string;
  job: {
    id: number;
    title: string;
    company_name: string;
    location: string;
  };
  relevance_score?: number;
  is_auto_applied: boolean;
  days_since_applied: number;
}

const Applications: React.FC = () => {
  const [applications, setApplications] = useState<Application[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchApplications();
  }, []);

  const fetchApplications = async () => {
    try {
      setLoading(true);
      setError('');
      const response = await axios.get('/api/v1/applications/with-jobs?limit=50');
      setApplications(response.data);
    } catch (error: any) {
      setError('Failed to fetch applications');
      console.error('Applications fetch error:', error);
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status: string) => {
    switch (status.toLowerCase()) {
      case 'submitted':
        return 'primary';
      case 'viewed':
        return 'info';
      case 'interview_scheduled':
        return 'success';
      case 'rejected':
        return 'error';
      case 'offer_received':
        return 'success';
      default:
        return 'default';
    }
  };

  const getStatusLabel = (status: string) => {
    return status.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
  };

  const getMatchScoreColor = (score?: number) => {
    if (!score) return 'default';
    if (score > 0.8) return 'success';
    if (score > 0.6) return 'warning';
    return 'error';
  };

  if (loading) {
    return (
      <Box>
        <Typography variant="h4" gutterBottom>
          Applications
        </Typography>
        <Typography>Loading applications...</Typography>
      </Box>
    );
  }

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        My Applications
      </Typography>

      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}

      {/* Summary Cards */}
      <Grid container spacing={3} sx={{ mb: 3 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography color="textSecondary" gutterBottom variant="body2">
                Total Applications
              </Typography>
              <Typography variant="h4" component="div">
                {applications.length}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography color="textSecondary" gutterBottom variant="body2">
                Auto-Applied
              </Typography>
              <Typography variant="h4" component="div">
                {applications.filter(app => app.is_auto_applied).length}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography color="textSecondary" gutterBottom variant="body2">
                In Progress
              </Typography>
              <Typography variant="h4" component="div">
                {applications.filter(app => 
                  ['submitted', 'viewed', 'interview_scheduled'].includes(app.status)
                ).length}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography color="textSecondary" gutterBottom variant="body2">
                Success Rate
              </Typography>
              <Typography variant="h4" component="div">
                {applications.length > 0 
                  ? Math.round((applications.filter(app => 
                      !['rejected', 'error'].includes(app.status)
                    ).length / applications.length) * 100)
                  : 0}%
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Applications Table */}
      <Card>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            Application History
          </Typography>
          
          <TableContainer component={Paper} elevation={0}>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Job Title</TableCell>
                  <TableCell>Company</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell>Applied</TableCell>
                  <TableCell>Match Score</TableCell>
                  <TableCell>Type</TableCell>
                  <TableCell>Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {applications.map((application) => (
                  <TableRow key={application.id} hover>
                    <TableCell>
                      <Typography variant="subtitle2">
                        {application.job.title}
                      </Typography>
                      {application.job.location && (
                        <Box display="flex" alignItems="center" gap={0.5} mt={0.5}>
                          <LocationOn fontSize="small" color="action" />
                          <Typography variant="caption" color="text.secondary">
                            {application.job.location}
                          </Typography>
                        </Box>
                      )}
                    </TableCell>
                    
                    <TableCell>
                      <Box display="flex" alignItems="center" gap={0.5}>
                        <Business fontSize="small" color="action" />
                        <Typography variant="body2">
                          {application.job.company_name}
                        </Typography>
                      </Box>
                    </TableCell>
                    
                    <TableCell>
                      <Chip
                        label={getStatusLabel(application.status)}
                        color={getStatusColor(application.status)}
                        size="small"
                      />
                    </TableCell>
                    
                    <TableCell>
                      <Box display="flex" alignItems="center" gap={0.5}>
                        <Schedule fontSize="small" color="action" />
                        <Typography variant="body2">
                          {new Date(application.applied_at).toLocaleDateString()}
                        </Typography>
                      </Box>
                      <Typography variant="caption" color="text.secondary">
                        {application.days_since_applied} days ago
                      </Typography>
                    </TableCell>
                    
                    <TableCell>
                      {application.relevance_score && (
                        <Chip
                          label={`${Math.round(application.relevance_score * 100)}%`}
                          color={getMatchScoreColor(application.relevance_score)}
                          size="small"
                          variant="outlined"
                        />
                      )}
                    </TableCell>
                    
                    <TableCell>
                      <Chip
                        label={application.is_auto_applied ? 'Auto' : 'Manual'}
                        color={application.is_auto_applied ? 'secondary' : 'default'}
                        size="small"
                        variant="outlined"
                      />
                    </TableCell>
                    
                    <TableCell>
                      <Tooltip title="View Details">
                        <IconButton size="small">
                          <ViewIcon />
                        </IconButton>
                      </Tooltip>
                      <Tooltip title="Edit Application">
                        <IconButton size="small">
                          <EditIcon />
                        </IconButton>
                      </Tooltip>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>

          {applications.length === 0 && (
            <Box textAlign="center" py={4}>
              <Typography variant="h6" color="text.secondary" gutterBottom>
                No applications yet
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Start applying to jobs to see your application history here.
              </Typography>
            </Box>
          )}
        </CardContent>
      </Card>
    </Box>
  );
};

export default Applications;
