import React, { useState, useEffect } from 'react';
import { Clock, FileText, Pill, Loader2 } from 'lucide-react';
import api from '../../api/axios';
import toast from 'react-hot-toast';

const History = () => {
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchHistory = async () => {
      try {
        const response = await api.get('/appointments/history');
        setHistory(response.data);
      } catch (err) {
        toast.error('Failed to load history.');
      } finally {
        setLoading(false);
      }
    };
    fetchHistory();
  }, []);

  if (loading) return <div className="flex justify-center py-20"><Loader2 className="animate-spin h-8 w-8 text-brand-500" /></div>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Medical History</h1>
        <p className="text-slate-400 text-sm mt-1">Review your past consultations and prescriptions.</p>
      </div>

      {history.length === 0 ? (
        <div className="glass-panel p-10 text-center rounded-2xl flex flex-col items-center border border-slate-700">
           <FileText className="h-12 w-12 text-slate-500 mb-4" />
           <p className="text-slate-300 font-medium">No history available</p>
           <p className="text-slate-500 text-sm mt-1">You haven't had any completed consultations.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {history.map(record => (
            <div key={record.id} className="glass-panel p-6 rounded-2xl border border-slate-700/50">
               <div className="flex flex-col md:flex-row md:items-center justify-between mb-4 pb-4 border-b border-slate-700/50">
                  <div>
                    <h3 className="text-lg font-semibold text-white">{record.doctor_name}</h3>
                    <p className="text-sm text-brand-400">{record.specialization}</p>
                  </div>
                  <div className="mt-2 md:mt-0 text-left md:text-right">
                    <p className="text-slate-300 font-medium flex items-center md:justify-end">
                       <Clock className="w-4 h-4 mr-1 text-slate-500" />
                       {new Date(record.recorded_at).toLocaleDateString('en-US', { disable12Hour: true, month: 'short', day: 'numeric', year: 'numeric' })}
                    </p>
                    <p className="text-xs text-slate-500 mt-1">Duration: {record.duration_minutes} mins</p>
                  </div>
               </div>

               <div>
                 <h4 className="flex items-center text-sm font-semibold text-slate-300 mb-2">
                   <Pill className="w-4 h-4 mr-2 text-emerald-400" />
                   Prescription Notes
                 </h4>
                 {record.prescription ? (
                    <div className="bg-slate-800/50 rounded-lg p-4 text-sm text-slate-400 font-mono whitespace-pre-wrap">
                      {JSON.stringify(record.prescription, null, 2)}
                    </div>
                 ) : (
                    <p className="text-sm text-slate-500 italic">No prescription was recorded for this visit.</p>
                 )}
               </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
export default History;
