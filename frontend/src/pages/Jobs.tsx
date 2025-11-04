import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Button,
  Chip,
  Grid,
  TextField,
  InputAdornment,
  IconButton,
  Alert,
} from '@mui/material';
import {
  Search as SearchIcon,
  LocationOn,
  Business,
  Schedule,
  TrendingUp,
} from '@mui/icons-material';
import axios from 'axios';

interface Job {
  id: number;
  title: string;
  company_name: string;
  location: string;
  description: string;
  is_easy_apply: boolean;
  posted_date: string;
  salary_range_str?: string;
  relevance_score?: number;
}

const Jobs: React.FC = () => {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    fetchJobs();
  }, []);

  const fetchJobs = async (query?: string) => {
    try {
      setLoading(true);
      setError('');
      
      const params = new URLSearchParams();
      if (query) params.append('query', query);
      params.append('limit', '20');
      params.append('is_easy_apply', 'true');
      
      const response = await axios.get(`/api/v1/jobs/search?${params}`);
      setJobs(response.data);
    } catch (error: any) {
      setError('Failed to fetch jobs');
      console.error('Jobs fetch error:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = () => {
    fetchJobs(searchQuery);
  };

  const handleApply = async (jobId: number) => {
    try {
      await axios.post(`/api/v1/automation/apply-to-job/${jobId}`);
      alert('Application submitted successfully!');
    } catch (error: any) {
      alert(error.response?.data?.detail || 'Failed to apply to job');
    }
  };

  const getMatchScoreColor = (score?: number) => {
    if (!score) return 'default';
    if (score > 0.8) return 'success';
    if (score > 0.6) return 'warning';
    return 'error';
  };

  const getMatchScoreLabel = (score?: number) => {
    if (!score) return 'No Score';
    if (score > 0.8) return 'Excellent Match';
    if (score > 0.6) return 'Good Match';
    if (score > 0.4) return 'Fair Match';
    return 'Poor Match';
  };

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Job Search
      </Typography>

      {/* Search Bar */}
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <TextField
            fullWidth
            placeholder="Search for jobs (e.g., Software Engineer, Data Analyst)"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && handleSearch()}
            InputProps={{
              startAdornment: (
                <InputAdornment position="start">
                  <SearchIcon />
                </InputAdornment>
              ),
              endAdornment: (
                <InputAdornment position="end">
                  <Button
                    variant="contained"
                    onClick={handleSearch}
                    disabled={loading}
                  >
                    Search
                  </Button>
                </InputAdornment>
              ),
            }}
          />
        </CardContent>
      </Card>

      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}

      {/* Job Results */}
      <Grid container spacing={3}>
        {jobs.map((job) => (
          <Grid item xs={12} key={job.id}>
            <Card className="job-card">
              <CardContent>
                <Box display="flex" justifyContent="space-between" alignItems="flex-start" mb={2}>
                  <Box flex={1}>
                    <Typography variant="h6" component="h3" gutterBottom>
                      {job.title}
                    </Typography>
                    
                    <Box display="flex" alignItems="center" gap={2} mb={1}>
                      <Box display="flex" alignItems="center" gap={0.5}>
                        <Business fontSize="small" color="action" />
                        <Typography variant="body2" color="text.secondary">
                          {job.company_name}
                        </Typography>
                      </Box>
                      
                      {job.location && (
                        <Box display="flex" alignItems="center" gap={0.5}>
                          <LocationOn fontSize="small" color="action" />
                          <Typography variant="body2" color="text.secondary">
                            {job.location}
                          </Typography>
                        </Box>
                      )}
                      
                      <Box display="flex" alignItems="center" gap={0.5}>
                        <Schedule fontSize="small" color="action" />
                        <Typography variant="body2" color="text.secondary">
                          {new Date(job.posted_date).toLocaleDateString()}
                        </Typography>
                      </Box>
                    </Box>

                    <Box display="flex" gap={1} mb={2}>
                      {job.is_easy_apply && (
                        <Chip
                          label="Easy Apply"
                          color="primary"
                          size="small"
                        />
                      )}
                      
                      {job.relevance_score && (
                        <Chip
                          label={getMatchScoreLabel(job.relevance_score)}
                          color={getMatchScoreColor(job.relevance_score)}
                          size="small"
                          icon={<TrendingUp />}
                        />
                      )}
                      
                      {job.salary_range_str && (
                        <Chip
                          label={job.salary_range_str}
                          variant="outlined"
                          size="small"
                        />
                      )}
                    </Box>

                    <Typography
                      variant="body2"
                      color="text.secondary"
                      sx={{
                        display: '-webkit-box',
                        WebkitLineClamp: 3,
                        WebkitBoxOrient: 'vertical',
                        overflow: 'hidden',
                      }}
                    >
                      {job.description}
                    </Typography>
                  </Box>

                  <Box ml={2}>
                    <Button
                      variant="contained"
                      color="primary"
                      onClick={() => handleApply(job.id)}
                      disabled={!job.is_easy_apply}
                    >
                      {job.is_easy_apply ? 'Quick Apply' : 'View Job'}
                    </Button>
                  </Box>
                </Box>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>

      {jobs.length === 0 && !loading && (
        <Card>
          <CardContent sx={{ textAlign: 'center', py: 4 }}>
            <Typography variant="h6" color="text.secondary" gutterBottom>
              No jobs found
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Try adjusting your search criteria or check back later for new opportunities.
            </Typography>
          </CardContent>
        </Card>
      )}

      {loading && (
        <Card>
          <CardContent sx={{ textAlign: 'center', py: 4 }}>
            <Typography variant="body1">
              Searching for jobs...
            </Typography>
          </CardContent>
        </Card>
      )}
    </Box>
  );
};

export default Jobs;
