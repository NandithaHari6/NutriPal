
import React, { useState } from 'react';
import './App.css';

function App() {
  const [dietary, setDietary] = useState('');
  const [healthConditions, setHealthConditions] = useState('');
  const [allergies, setAllergies] = useState('');
  const [file, setFile] = useState(null);
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setResults(null);

    const formData = new FormData();
    formData.append('file', file);

    const userPreferences = {
      dietary: dietary.split(',').map(item => item.trim()),
      health_conditions: healthConditions.split(',').map(item => item.trim()),
      allergies: allergies.split(',').map(item => item.trim()),
    };

    formData.append('user_preferences_str', JSON.stringify(userPreferences));

    try {
      const response = await fetch('http://localhost:8000/analyze-ingredients/', {
        method: 'POST',
        body: formData,
      });
      const data = await response.json();
      setResults(data);
    } catch (error) {
      console.error('Error:', error);
      setResults({ error: 'An error occurred. Please try again.' });
    }
    setLoading(false);
  };

  return (
    <div className="App">
      <header className="App-header">
        <h1>Ingredient Analyzer</h1>
      </header>
      <main>
        <form onSubmit={handleSubmit}>
          <div className="preferences">
            <h2>Your Preferences</h2>
            <div className="form-group">
              <label>Dietary (comma-separated):</label>
              <input type="text" value={dietary} onChange={(e) => setDietary(e.target.value)} placeholder="e.g., vegan, gluten-free" />
            </div>
            <div className="form-group">
              <label>Health Conditions (comma-separated):</label>
              <input type="text" value={healthConditions} onChange={(e) => setHealthConditions(e.target.value)} placeholder="e.g., diabetic, pcos" />
            </div>
            <div className="form-group">
              <label>Allergies (comma-separated):</label>
              <input type="text" value={allergies} onChange={(e) => setAllergies(e.target.value)} placeholder="e.g., peanuts, soy" />
            </div>
          </div>
          <div className="upload-section">
            <h2>Upload Ingredient Label</h2>
            <input type="file" onChange={(e) => setFile(e.target.files[0])} />
            <button type="submit" disabled={!file || loading}>
              {loading ? 'Analyzing...' : 'Analyze'}
            </button>
          </div>
        </form>
        {results && (
          <div className="results">
            <h2>Analysis Results</h2>
            {Object.entries(results).map(([key, value]) => (
              <div key={key} className="result-item">
                <strong>{key.replace('_', ' ')}:</strong> 
                <span className={typeof value === 'string' && (value.toLowerCase().includes('no') || value.toLowerCase().includes('yes')) ? (value.toLowerCase().includes('no') ? 'warning' : 'safe') : ''}>
                  {typeof value === 'object' ? JSON.stringify(value, null, 2) : value}
                </span>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
