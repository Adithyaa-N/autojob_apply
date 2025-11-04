import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Button,
  Grid,
  Alert,
  Chip,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
} from '@mui/material';
import {
  CloudUpload,
  Description,
  Star,
  StarBorder,
  Delete,
  Visibility,
} from '@mui/icons-material';
import { useDropzone } from 'react-dropzone';
import axios from 'axios';

interface Resume {
  id: number;
  filename: string;
  original_filename: string;
  file_size: number;
  file_type: string;
  is_primary: boolean;
  is_processed: boolean;
  created_at: string;
  file_size_mb: number;
  all_skills: string[];
  total_experience_years: number;
}

const Resumes: React.FC = () => {
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const [uploadDialog, setUploadDialog] = useState(false);

  useEffect(() => {
    fetchResumes();
  }, []);

  const fetchResumes = async () => {
    try {
      setLoading(true);
      setError('');
      const response = await axios.get('/api/v1/resumes/');
      setResumes(response.data);
    } catch (error: any) {
      setError('Failed to fetch resumes');
      console.error('Resumes fetch error:', error);
    } finally {
      setLoading(false);
    }
  };

  const onDrop = async (acceptedFiles: File[]) => {
    const file = acceptedFiles[0];
    if (!file) return;

    try {
      setUploading(true);
      const formData = new FormData();
      formData.append('file', file);

      await axios.post('/api/v1/resumes/upload', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      setUploadDialog(false);
      fetchResumes();
    } catch (error: any) {
      setError(error.response?.data?.detail || 'Failed to upload resume');
    } finally {
      setUploading(false);
    }
  };

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'application/msword': ['.doc'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
    },
    maxFiles: 1,
    maxSize: 10 * 1024 * 1024, // 10MB
  });

  const handleSetPrimary = async (resumeId: number) => {
    try {
      await axios.post(`/api/v1/resumes/${resumeId}/set-primary`);
      fetchResumes();
    } catch (error: any) {
      setError(error.response?.data?.detail || 'Failed to set primary resume');
    }
  };

  const handleDelete = async (resumeId: number) => {
    if (!window.confirm('Are you sure you want to delete this resume?')) {
      return;
    }

    try {
      await axios.delete(`/api/v1/resumes/${resumeId}`);
      fetchResumes();
    } catch (error: any) {
      setError(error.response?.data?.detail || 'Failed to delete resume');
    }
  };

  const formatFileSize = (bytes: number) => {
    return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
  };

  if (loading) {
    return (
      <Box>
        <Typography variant="h4" gutterBottom>
          Resumes
        </Typography>
        <Typography>Loading resumes...</Typography>
      </Box>
    );
  }

  return (
    <Box>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4" gutterBottom>
          My Resumes
        </Typography>
        <Button
          variant="contained"
          startIcon={<CloudUpload />}
          onClick={() => setUploadDialog(true)}
        >
          Upload Resume
        </Button>
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}

      {/* Upload Dialog */}
      <Dialog open={uploadDialog} onClose={() => setUploadDialog(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Upload Resume</DialogTitle>
        <DialogContent>
          <Box
            {...getRootProps()}
            sx={{
              border: '2px dashed #ccc',
              borderRadius: 2,
              p: 4,
              textAlign: 'center',
              cursor: 'pointer',
              backgroundColor: isDragActive ? 'action.hover' : 'background.paper',
              '&:hover': {
                backgroundColor: 'action.hover',
              },
            }}
          >
            <input {...getInputProps()} />
            <CloudUpload sx={{ fontSize: 48, color: 'text.secondary', mb: 2 }} />
            <Typography variant="h6" gutterBottom>
              {isDragActive ? 'Drop your resume here' : 'Drag & drop your resume here'}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Supports PDF, DOC, and DOCX files up to 10MB
            </Typography>
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setUploadDialog(false)}>Cancel</Button>
        </DialogActions>
      </Dialog>

      {/* Resumes Grid */}
      <Grid container spacing={3}>
        {resumes.map((resume) => (
          <Grid item xs={12} md={6} lg={4} key={resume.id}>
            <Card sx={{ height: '100%', position: 'relative' }}>
              {resume.is_primary && (
                <Chip
                  label="Primary"
                  color="primary"
                  size="small"
                  sx={{
                    position: 'absolute',
                    top: 8,
                    right: 8,
                    zIndex: 1,
                  }}
                />
              )}
              
              <CardContent>
                <Box display="flex" alignItems="center" gap={1} mb={2}>
                  <Description color="primary" />
                  <Typography variant="h6" component="div" noWrap>
                    {resume.original_filename}
                  </Typography>
                </Box>

                <Box mb={2}>
                  <Typography variant="body2" color="text.secondary">
                    File Type: {resume.file_type.toUpperCase()}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Size: {formatFileSize(resume.file_size)}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Uploaded: {new Date(resume.created_at).toLocaleDateString()}
                  </Typography>
                </Box>

                {resume.is_processed && (
                  <Box mb={2}>
                    <Typography variant="body2" color="text.secondary">
                      Experience: {resume.total_experience_years} years
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      Skills: {resume.all_skills.length} identified
                    </Typography>
                  </Box>
                )}

                <Box display="flex" gap={1} mb={2}>
                  <Chip
                    label={resume.is_processed ? 'Processed' : 'Processing...'}
                    color={resume.is_processed ? 'success' : 'warning'}
                    size="small"
                  />
                </Box>

                <Box display="flex" justifyContent="space-between" alignItems="center">
                  <Box>
                    <IconButton
                      onClick={() => handleSetPrimary(resume.id)}
                      disabled={resume.is_primary}
                      title={resume.is_primary ? 'Primary Resume' : 'Set as Primary'}
                    >
                      {resume.is_primary ? <Star color="primary" /> : <StarBorder />}
                    </IconButton>
                    
                    <IconButton title="View Details">
                      <Visibility />
                    </IconButton>
                  </Box>

                  <IconButton
                    onClick={() => handleDelete(resume.id)}
                    color="error"
                    title="Delete Resume"
                  >
                    <Delete />
                  </IconButton>
                </Box>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>

      {resumes.length === 0 && (
        <Card>
          <CardContent sx={{ textAlign: 'center', py: 4 }}>
            <Description sx={{ fontSize: 64, color: 'text.secondary', mb: 2 }} />
            <Typography variant="h6" color="text.secondary" gutterBottom>
              No resumes uploaded yet
            </Typography>
            <Typography variant="body2" color="text.secondary" mb={3}>
              Upload your resume to get started with AI-powered job matching and auto-apply features.
            </Typography>
            <Button
              variant="contained"
              startIcon={<CloudUpload />}
              onClick={() => setUploadDialog(true)}
            >
              Upload Your First Resume
            </Button>
          </CardContent>
        </Card>
      )}

      {uploading && (
        <Alert severity="info" sx={{ mt: 2 }}>
          Uploading and processing your resume... This may take a few moments.
        </Alert>
      )}
    </Box>
  );
};

export default Resumes;
