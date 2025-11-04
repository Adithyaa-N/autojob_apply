import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  TextField,
  Button,
  Grid,
  Switch,
  FormControlLabel,
  Chip,
  Alert,
  Divider,
  Slider,
} from '@mui/material';
import { useAuth } from '../contexts/AuthContext';
import axios from 'axios';

interface UserPreferences {
  job_titles: string[];
  locations: string[];
  experience_levels: string[];
  keywords_include: string[];
  keywords_exclude: string[];
  company_preferences: {
    include: string[];
    exclude: string[];
  };
  salary_range: {
    min: number;
    max: number;
  };
  remote_preference: string;
}

interface AutoApplySettings {
  enabled: boolean;
  max_applications_per_day: number;
  max_applications_per_hour: number;
  minimum_relevance_score: number;
  use_ai_cover_letter: boolean;
  apply_to_easy_apply_only: boolean;
  exclude_companies: string[];
  required_keywords: string[];
  excluded_keywords: string[];
}

const Settings: React.FC = () => {
  const { user } = useAuth();
  const [preferences, setPreferences] = useState<UserPreferences>({
    job_titles: [],
    locations: [],
    experience_levels: [],
    keywords_include: [],
    keywords_exclude: [],
    company_preferences: { include: [], exclude: [] },
    salary_range: { min: 0, max: 200000 },
    remote_preference: 'any',
  });
  
  const [autoApplySettings, setAutoApplySettings] = useState<AutoApplySettings>({
    enabled: false,
    max_applications_per_day: 50,
    max_applications_per_hour: 10,
    minimum_relevance_score: 0.7,
    use_ai_cover_letter: true,
    apply_to_easy_apply_only: true,
    exclude_companies: [],
    required_keywords: [],
    excluded_keywords: [],
  });

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  // Form inputs
  const [jobTitleInput, setJobTitleInput] = useState('');
  const [locationInput, setLocationInput] = useState('');
  const [keywordInput, setKeywordInput] = useState('');
  const [excludeKeywordInput, setExcludeKeywordInput] = useState('');

  useEffect(() => {
    fetchSettings();
  }, []);

  const fetchSettings = async () => {
    try {
      setLoading(true);
      const [prefsResponse, autoApplyResponse] = await Promise.all([
        axios.get('/api/v1/users/me/preferences'),
        axios.get('/api/v1/automation/settings'),
      ]);

      if (prefsResponse.data.job_preferences) {
        setPreferences(prefsResponse.data.job_preferences);
      }
      setAutoApplySettings(autoApplyResponse.data);
    } catch (error: any) {
      setError('Failed to load settings');
      console.error('Settings fetch error:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSavePreferences = async () => {
    try {
      setSaving(true);
      setError('');
      
      await axios.put('/api/v1/users/me/preferences', preferences);
      setSuccess('Job preferences saved successfully!');
      
      setTimeout(() => setSuccess(''), 3000);
    } catch (error: any) {
      setError(error.response?.data?.detail || 'Failed to save preferences');
    } finally {
      setSaving(false);
    }
  };

  const handleSaveAutoApplySettings = async () => {
    try {
      setSaving(true);
      setError('');
      
      await axios.put('/api/v1/automation/settings', autoApplySettings);
      setSuccess('Auto-apply settings saved successfully!');
      
      setTimeout(() => setSuccess(''), 3000);
    } catch (error: any) {
      setError(error.response?.data?.detail || 'Failed to save auto-apply settings');
    } finally {
      setSaving(false);
    }
  };

  const addJobTitle = () => {
    if (jobTitleInput.trim() && !preferences.job_titles.includes(jobTitleInput.trim())) {
      setPreferences({
        ...preferences,
        job_titles: [...preferences.job_titles, jobTitleInput.trim()],
      });
      setJobTitleInput('');
    }
  };

  const removeJobTitle = (title: string) => {
    setPreferences({
      ...preferences,
      job_titles: preferences.job_titles.filter(t => t !== title),
    });
  };

  const addLocation = () => {
    if (locationInput.trim() && !preferences.locations.includes(locationInput.trim())) {
      setPreferences({
        ...preferences,
        locations: [...preferences.locations, locationInput.trim()],
      });
      setLocationInput('');
    }
  };

  const removeLocation = (location: string) => {
    setPreferences({
      ...preferences,
      locations: preferences.locations.filter(l => l !== location),
    });
  };

  const addKeyword = () => {
    if (keywordInput.trim() && !preferences.keywords_include.includes(keywordInput.trim())) {
      setPreferences({
        ...preferences,
        keywords_include: [...preferences.keywords_include, keywordInput.trim()],
      });
      setKeywordInput('');
    }
  };

  const removeKeyword = (keyword: string) => {
    setPreferences({
      ...preferences,
      keywords_include: preferences.keywords_include.filter(k => k !== keyword),
    });
  };

  const addExcludeKeyword = () => {
    if (excludeKeywordInput.trim() && !preferences.keywords_exclude.includes(excludeKeywordInput.trim())) {
      setPreferences({
        ...preferences,
        keywords_exclude: [...preferences.keywords_exclude, excludeKeywordInput.trim()],
      });
      setExcludeKeywordInput('');
    }
  };

  const removeExcludeKeyword = (keyword: string) => {
    setPreferences({
      ...preferences,
      keywords_exclude: preferences.keywords_exclude.filter(k => k !== keyword),
    });
  };

  if (loading) {
    return (
      <Box>
        <Typography variant="h4" gutterBottom>
          Settings
        </Typography>
        <Typography>Loading settings...</Typography>
      </Box>
    );
  }

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Settings
      </Typography>

      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}

      {success && (
        <Alert severity="success" sx={{ mb: 3 }}>
          {success}
        </Alert>
      )}

      <Grid container spacing={3}>
        {/* Job Preferences */}
        <Grid item xs={12} lg={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Job Preferences
              </Typography>

              {/* Job Titles */}
              <Box mb={3}>
                <Typography variant="subtitle2" gutterBottom>
                  Preferred Job Titles
                </Typography>
                <Box display="flex" gap={1} mb={1}>
                  <TextField
                    size="small"
                    placeholder="e.g., Software Engineer"
                    value={jobTitleInput}
                    onChange={(e) => setJobTitleInput(e.target.value)}
                    onKeyPress={(e) => e.key === 'Enter' && addJobTitle()}
                    fullWidth
                  />
                  <Button onClick={addJobTitle} variant="outlined">
                    Add
                  </Button>
                </Box>
                <Box display="flex" flexWrap="wrap" gap={1}>
                  {preferences.job_titles.map((title) => (
                    <Chip
                      key={title}
                      label={title}
                      onDelete={() => removeJobTitle(title)}
                      color="primary"
                    />
                  ))}
                </Box>
              </Box>

              {/* Locations */}
              <Box mb={3}>
                <Typography variant="subtitle2" gutterBottom>
                  Preferred Locations
                </Typography>
                <Box display="flex" gap={1} mb={1}>
                  <TextField
                    size="small"
                    placeholder="e.g., San Francisco, Remote"
                    value={locationInput}
                    onChange={(e) => setLocationInput(e.target.value)}
                    onKeyPress={(e) => e.key === 'Enter' && addLocation()}
                    fullWidth
                  />
                  <Button onClick={addLocation} variant="outlined">
                    Add
                  </Button>
                </Box>
                <Box display="flex" flexWrap="wrap" gap={1}>
                  {preferences.locations.map((location) => (
                    <Chip
                      key={location}
                      label={location}
                      onDelete={() => removeLocation(location)}
                      color="secondary"
                    />
                  ))}
                </Box>
              </Box>

              {/* Salary Range */}
              <Box mb={3}>
                <Typography variant="subtitle2" gutterBottom>
                  Salary Range (USD)
                </Typography>
                <Box px={2}>
                  <Slider
                    value={[preferences.salary_range.min, preferences.salary_range.max]}
                    onChange={(_, newValue) => {
                      const [min, max] = newValue as number[];
                      setPreferences({
                        ...preferences,
                        salary_range: { min, max },
                      });
                    }}
                    valueLabelDisplay="auto"
                    min={0}
                    max={300000}
                    step={5000}
                    valueLabelFormat={(value) => `$${value.toLocaleString()}`}
                  />
                </Box>
                <Typography variant="body2" color="text.secondary">
                  ${preferences.salary_range.min.toLocaleString()} - ${preferences.salary_range.max.toLocaleString()}
                </Typography>
              </Box>

              {/* Keywords */}
              <Box mb={3}>
                <Typography variant="subtitle2" gutterBottom>
                  Required Keywords
                </Typography>
                <Box display="flex" gap={1} mb={1}>
                  <TextField
                    size="small"
                    placeholder="e.g., Python, React"
                    value={keywordInput}
                    onChange={(e) => setKeywordInput(e.target.value)}
                    onKeyPress={(e) => e.key === 'Enter' && addKeyword()}
                    fullWidth
                  />
                  <Button onClick={addKeyword} variant="outlined">
                    Add
                  </Button>
                </Box>
                <Box display="flex" flexWrap="wrap" gap={1}>
                  {preferences.keywords_include.map((keyword) => (
                    <Chip
                      key={keyword}
                      label={keyword}
                      onDelete={() => removeKeyword(keyword)}
                      color="success"
                    />
                  ))}
                </Box>
              </Box>

              {/* Excluded Keywords */}
              <Box mb={3}>
                <Typography variant="subtitle2" gutterBottom>
                  Excluded Keywords
                </Typography>
                <Box display="flex" gap={1} mb={1}>
                  <TextField
                    size="small"
                    placeholder="e.g., PHP, Cold Calling"
                    value={excludeKeywordInput}
                    onChange={(e) => setExcludeKeywordInput(e.target.value)}
                    onKeyPress={(e) => e.key === 'Enter' && addExcludeKeyword()}
                    fullWidth
                  />
                  <Button onClick={addExcludeKeyword} variant="outlined">
                    Add
                  </Button>
                </Box>
                <Box display="flex" flexWrap="wrap" gap={1}>
                  {preferences.keywords_exclude.map((keyword) => (
                    <Chip
                      key={keyword}
                      label={keyword}
                      onDelete={() => removeExcludeKeyword(keyword)}
                      color="error"
                    />
                  ))}
                </Box>
              </Box>

              <Button
                variant="contained"
                onClick={handleSavePreferences}
                disabled={saving}
                fullWidth
              >
                Save Job Preferences
              </Button>
            </CardContent>
          </Card>
        </Grid>

        {/* Auto-Apply Settings */}
        <Grid item xs={12} lg={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Auto-Apply Settings
              </Typography>

              <Box mb={3}>
                <FormControlLabel
                  control={
                    <Switch
                      checked={autoApplySettings.enabled}
                      onChange={(e) =>
                        setAutoApplySettings({
                          ...autoApplySettings,
                          enabled: e.target.checked,
                        })
                      }
                    />
                  }
                  label="Enable Auto-Apply"
                />
              </Box>

              <Box mb={3}>
                <Typography variant="subtitle2" gutterBottom>
                  Daily Application Limit
                </Typography>
                <TextField
                  type="number"
                  value={autoApplySettings.max_applications_per_day}
                  onChange={(e) =>
                    setAutoApplySettings({
                      ...autoApplySettings,
                      max_applications_per_day: parseInt(e.target.value) || 0,
                    })
                  }
                  fullWidth
                  inputProps={{ min: 1, max: 100 }}
                />
              </Box>

              <Box mb={3}>
                <Typography variant="subtitle2" gutterBottom>
                  Hourly Application Limit
                </Typography>
                <TextField
                  type="number"
                  value={autoApplySettings.max_applications_per_hour}
                  onChange={(e) =>
                    setAutoApplySettings({
                      ...autoApplySettings,
                      max_applications_per_hour: parseInt(e.target.value) || 0,
                    })
                  }
                  fullWidth
                  inputProps={{ min: 1, max: 20 }}
                />
              </Box>

              <Box mb={3}>
                <Typography variant="subtitle2" gutterBottom>
                  Minimum Match Score ({Math.round(autoApplySettings.minimum_relevance_score * 100)}%)
                </Typography>
                <Slider
                  value={autoApplySettings.minimum_relevance_score}
                  onChange={(_, value) =>
                    setAutoApplySettings({
                      ...autoApplySettings,
                      minimum_relevance_score: value as number,
                    })
                  }
                  min={0.1}
                  max={1.0}
                  step={0.1}
                  valueLabelDisplay="auto"
                  valueLabelFormat={(value) => `${Math.round(value * 100)}%`}
                />
              </Box>

              <Box mb={3}>
                <FormControlLabel
                  control={
                    <Switch
                      checked={autoApplySettings.use_ai_cover_letter}
                      onChange={(e) =>
                        setAutoApplySettings({
                          ...autoApplySettings,
                          use_ai_cover_letter: e.target.checked,
                        })
                      }
                    />
                  }
                  label="Use AI-Generated Cover Letters"
                />
              </Box>

              <Box mb={3}>
                <FormControlLabel
                  control={
                    <Switch
                      checked={autoApplySettings.apply_to_easy_apply_only}
                      onChange={(e) =>
                        setAutoApplySettings({
                          ...autoApplySettings,
                          apply_to_easy_apply_only: e.target.checked,
                        })
                      }
                    />
                  }
                  label="Easy Apply Jobs Only"
                />
              </Box>

              <Button
                variant="contained"
                onClick={handleSaveAutoApplySettings}
                disabled={saving}
                fullWidth
              >
                Save Auto-Apply Settings
              </Button>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

export default Settings;
