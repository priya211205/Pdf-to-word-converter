import React, { useState, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Upload, FileText, Download, CheckCircle, AlertCircle, Loader2, Sparkles } from 'lucide-react';
import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000';

function App() {
  const [file, setFile] = useState(null);
  const [status, setStatus] = useState('idle'); // idle, uploading, processing, success, error
  const [errorMessage, setErrorMessage] = useState('');
  const [isHighAccuracy, setIsHighAccuracy] = useState(false);
  const [downloadUrl, setDownloadUrl] = useState(null);
  const [convertedFilename, setConvertedFilename] = useState('');
  const [history, setHistory] = useState(() => {
    const saved = localStorage.getItem('pdf_converter_history');
    return saved ? JSON.parse(saved) : [];
  });
  const fileInputRef = useRef(null);

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile && selectedFile.type === 'application/pdf') {
      setFile(selectedFile);
      setStatus('idle');
    } else {
      setErrorMessage('Please select a valid PDF file.');
      setStatus('error');
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    const droppedFile = e.dataTransfer.files[0];
    if (droppedFile && droppedFile.type === 'application/pdf') {
      setFile(droppedFile);
      setStatus('idle');
    } else {
      setErrorMessage('Please drop a valid PDF file.');
      setStatus('error');
    }
  };

  const handleConvert = async () => {
    if (!file) return;

    setStatus('uploading');
    const formData = new FormData();
    formData.append('file', file);
    formData.append('high_accuracy', isHighAccuracy);

    try {
      setStatus('processing');
      const response = await axios.post(`${API_BASE_URL}/convert`, formData, {
        responseType: 'blob',
      });

      // Create download link
      const blob = new Blob([response.data], { type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' });
      const url = window.URL.createObjectURL(blob);
      setDownloadUrl(url);
      setConvertedFilename(file.name.replace(/\.pdf$/i, '') + '.docx');
      
      const newHistoryItem = {
        id: Date.now(),
        name: file.name.replace(/\.pdf$/i, '') + '.docx',
        date: new Date().toLocaleString(),
        size: (file.size / 1024 / 1024).toFixed(2) + ' MB',
        url: url // Store the blob URL in history
      };
      
      const updatedHistory = [newHistoryItem, ...history].slice(0, 10);
      setHistory(updatedHistory);
      localStorage.setItem('pdf_converter_history', JSON.stringify(updatedHistory));

      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', file.name.replace(/\.pdf$/i, '') + '.docx');
      document.body.appendChild(link);
      link.click();
      link.remove();

      setStatus('success');
    } catch (err) {
      console.error(err);
      
      let message = 'An error occurred during conversion.';
      if (err.response?.data instanceof Blob) {
        const text = await err.response.data.text();
        try {
          const json = JSON.parse(text);
          message = json.detail || message;
        } catch (e) {
          message = text || message;
        }
      } else {
        message = err.response?.data?.detail || err.message || message;
      }
      
      setErrorMessage(message);
      setStatus('error');
    }
  };

  return (
    <div className="min-h-screen flex flex-col items-center justify-center p-6">
      <header className="mb-12 text-center">
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
        >
          <h1 className="text-5xl font-bold mb-4 title-gradient">PDF to Word</h1>
          <p className="text-lg text-slate-400 max-w-md mx-auto">
            Experience high-precision, layout-aware conversion with a single click.
          </p>
        </motion.div>
      </header>

      <main className="w-full max-w-2xl">
        <motion.div
          className="glass p-8 relative overflow-hidden"
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.5, delay: 0.2 }}
        >
          {/* Animated Background Element */}
          <div className="absolute -top-24 -right-24 w-64 h-64 bg-indigo-500/10 rounded-full blur-3xl pointer-events-none" />
          <div className="absolute -bottom-24 -left-24 w-64 h-64 bg-purple-500/10 rounded-full blur-3xl pointer-events-none" />

          <AnimatePresence mode="wait">
            {status === 'success' ? (
              <motion.div
                key="success"
                className="text-center py-12"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
              >
                <div className="w-20 h-20 bg-green-500/20 rounded-full flex items-center justify-center mx-auto mb-6">
                  <CheckCircle className="text-green-500 w-10 h-10" />
                </div>
                <h2 className="text-2xl font-bold mb-2">Conversion Complete!</h2>
                <p className="text-slate-400 mb-8">Your Word document <strong>{convertedFilename}</strong> is ready.</p>
                <div className="flex flex-col gap-4 items-center">
                  <a 
                    href={downloadUrl} 
                    download={convertedFilename}
                    className="btn btn-primary w-full max-w-xs"
                  >
                    <Download size={18} /> Download Word File
                  </a>
                  <button 
                    className="text-slate-400 text-sm hover:text-white transition-colors"
                    onClick={() => {
                      if (downloadUrl) window.URL.revokeObjectURL(downloadUrl);
                      setFile(null);
                      setDownloadUrl(null);
                      setStatus('idle');
                    }}
                  >
                    Convert Another File
                  </button>
                </div>
              </motion.div>
            ) : status === 'processing' || status === 'uploading' ? (
              <motion.div
                key="loading"
                className="text-center py-12"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
              >
                <div className="relative w-24 h-24 mx-auto mb-8">
                  <motion.div 
                    className="absolute inset-0 border-4 border-indigo-500/20 border-t-indigo-500 rounded-full"
                    animate={{ rotate: 360 }}
                    transition={{ repeat: Infinity, duration: 1, ease: "linear" }}
                  />
                  <Loader2 className="absolute inset-0 m-auto w-10 h-10 text-indigo-400 animate-pulse" />
                </div>
                <h2 className="text-2xl font-bold mb-2">
                  {status === 'uploading' ? 'Uploading...' : 'Converting...'}
                </h2>
                <p className="text-slate-400">Our AI is analyzing document layout and styles.</p>
              </motion.div>
            ) : (
              <motion.div
                key="form"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
              >
                <div 
                  className={`border-2 border-dashed rounded-xl p-12 text-center transition-colors cursor-pointer
                    ${file ? 'border-indigo-500/50 bg-indigo-500/5' : 'border-slate-700 hover:border-slate-500'}`}
                  onDragOver={(e) => e.preventDefault()}
                  onDrop={handleDrop}
                  onClick={() => fileInputRef.current.click()}
                >
                  <input 
                    type="file" 
                    className="hidden" 
                    accept=".pdf" 
                    onChange={handleFileChange}
                    ref={fileInputRef}
                  />
                  
                  {file ? (
                    <div className="flex flex-col items-center">
                      <div className="w-16 h-16 bg-indigo-500/20 rounded-xl flex items-center justify-center mb-4">
                        <FileText className="text-indigo-400 w-8 h-8" />
                      </div>
                      <p className="font-semibold text-lg mb-1">{file.name}</p>
                      <p className="text-sm text-slate-500">{(file.size / 1024 / 1024).toFixed(2)} MB</p>
                    </div>
                  ) : (
                    <div className="flex flex-col items-center">
                      <div className="w-16 h-16 bg-slate-800 rounded-xl flex items-center justify-center mb-4">
                        <Upload className="text-slate-400 w-8 h-8" />
                      </div>
                      <p className="font-semibold text-lg mb-1">Click or drag PDF here</p>
                      <p className="text-sm text-slate-500">Maximum file size: 50MB</p>
                    </div>
                  )}
                </div>

                <div className="mt-8 flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <label className="relative inline-flex items-center cursor-pointer">
                      <input 
                        type="checkbox" 
                        className="sr-only peer"
                        checked={isHighAccuracy}
                        onChange={() => setIsHighAccuracy(!isHighAccuracy)}
                      />
                      <div className="w-11 h-6 bg-slate-700 rounded-full peer peer-checked:bg-indigo-600 transition-colors relative">
                        <div className={`absolute top-[2px] left-[2px] bg-white rounded-full h-5 w-5 transition-all ${isHighAccuracy ? 'translate-x-5' : ''}`}></div>
                      </div>
                    </label>
                    <span className="text-sm font-medium text-slate-300 flex items-center gap-1">
                      High Accuracy Mode <Sparkles size={14} className="text-amber-400" />
                    </span>
                  </div>

                  <button 
                    className="btn btn-primary px-8"
                    disabled={!file || status === 'uploading' || status === 'processing'}
                    onClick={handleConvert}
                  >
                    Convert Now
                  </button>
                </div>

                {status === 'error' && (
                  <motion.div 
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="mt-6 p-4 bg-red-500/10 border border-red-500/20 rounded-lg flex items-center gap-3 text-red-400 text-sm"
                  >
                    <AlertCircle size={18} />
                    {errorMessage}
                  </motion.div>
                )}
              </motion.div>
            )}
          </AnimatePresence>
        </motion.div>

        <AnimatePresence>
          {history.length > 0 && (
            <motion.div 
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="mt-12 w-full"
            >
              <h2 className="text-xl font-bold mb-6 flex items-center gap-2">
                <FileText size={20} className="text-indigo-400" /> Recent Conversions
              </h2>
              <div className="grid gap-4">
                {history.map((item) => (
                  <motion.div 
                    key={item.id}
                    layout
                    className="glass p-4 flex items-center justify-between group hover:border-indigo-500/30 transition-all"
                  >
                    <div className="flex items-center gap-4">
                      <div className="w-10 h-10 bg-indigo-500/10 rounded-lg flex items-center justify-center text-indigo-400">
                        <FileText size={20} />
                      </div>
                      <div>
                        <p className="font-semibold text-sm">{item.name}</p>
                        <p className="text-xs text-slate-500">{item.date} • {item.size}</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                      <a 
                        href={item.url}
                        download={item.name}
                        className="p-2 hover:bg-slate-800 rounded-lg text-slate-400 hover:text-white"
                        title="Download"
                      >
                        <Download size={18} />
                      </a>
                    </div>
                  </motion.div>
                ))}
                <button 
                  className="text-xs text-slate-600 hover:text-slate-400 mt-2 self-start"
                  onClick={() => {
                    setHistory([]);
                    localStorage.removeItem('pdf_converter_history');
                  }}
                >
                  Clear History
                </button>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        <motion.div 
          className="mt-8 grid grid-cols-3 gap-4"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.8 }}
        >
          {[
            { icon: <Sparkles size={18} />, title: 'Layout Aware', desc: 'Preserves columns and tables' },
            { icon: <FileText size={18} />, title: 'Smart Fonts', desc: 'Maintains styling and sizes' },
            { icon: <CheckCircle size={18} />, title: 'Secure', desc: 'Files deleted after processing' },
          ].map((item, i) => (
            <div key={i} className="text-center p-4">
              <div className="text-indigo-400 mb-2 flex justify-center">{item.icon}</div>
              <h3 className="text-sm font-semibold mb-1">{item.title}</h3>
              <p className="text-xs text-slate-500">{item.desc}</p>
            </div>
          ))}
        </motion.div>
      </main>

      <footer className="mt-auto py-8 text-slate-600 text-sm">
        &copy; 2026 PDF to Word Converter. Built with Antigravity.
      </footer>
    </div>
  );
}

export default App;
