import React, { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, X, FileText, Loader } from 'lucide-react';
import { motion } from 'framer-motion';
import { chatbotAPI } from '@/services/api';
import toast from 'react-hot-toast';

interface PdfUploadProps {
  onClose?: () => void;
}

const PdfUpload: React.FC<PdfUploadProps> = ({ onClose }) => {
  const [uploading, setUploading] = useState(false);
  const [file, setFile] = useState<File | null>(null);

  const onDrop = useCallback((acceptedFiles: File[]) => {
    const pdf = acceptedFiles.find((f) => f.type === 'application/pdf' || f.name.toLowerCase().endsWith('.pdf')) || null;
    setFile(pdf ?? null);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'] },
    maxSize: 50 * 1024 * 1024, // 50MB
    multiple: false,
  });

  const handleUpload = async () => {
    if (!file) return;
    setUploading(true);
    try {
      const result = await chatbotAPI.uploadPDF(file);
      toast.success(`PDF "${file.name}" cargado. Procesando...`);
      // Poll simple (fire-and-forget)
      void chatbotAPI.getProcessingStatus(result.task_id).catch(() => {});
      setFile(null);
      onClose?.();
    } catch (error: any) {
      toast.error(`Error al cargar PDF: ${error.message}`);
    } finally {
      setUploading(false);
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-white rounded-xl border border-gray-200 p-4"
    >
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-base font-semibold text-gray-800">Cargar PDF de internacionalización</h3>
        {onClose && (
          <button onClick={onClose} className="p-1 hover:bg-gray-100 rounded-lg">
            <X className="w-5 h-5 text-gray-600" />
          </button>
        )}
      </div>

      <div
        {...getRootProps()}
        className={`border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors ${
          isDragActive ? 'border-aje-blue bg-aje-blue/5' : 'border-gray-300 hover:border-gray-400'
        }`}
      >
        <input {...getInputProps()} />
        <Upload className="w-12 h-12 mx-auto mb-4 text-gray-400" />
        <p className="text-gray-700 font-medium">Arrastra y suelta el PDF aquí, o haz clic para seleccionar</p>
        <p className="text-sm text-gray-500 mt-1">Solo PDF (máx. 50MB)</p>
      </div>

      {file && (
        <div className="mt-4 flex items-center justify-between p-3 bg-gray-50 rounded-lg">
          <div className="flex items-center gap-3">
            <FileText className="w-6 h-6 text-red-500" />
            <div>
              <p className="text-sm font-medium text-gray-800">{file.name}</p>
              <p className="text-xs text-gray-500">{(file.size / 1024 / 1024).toFixed(2)} MB</p>
            </div>
          </div>
          <button onClick={() => setFile(null)} className="p-1 hover:bg-gray-200 rounded-lg">
            <X className="w-4 h-4 text-gray-600" />
          </button>
        </div>
      )}

      <div className="mt-4 flex justify-end">
        <button
          onClick={handleUpload}
          disabled={!file || uploading}
          className="px-4 py-2 bg-gradient-to-r from-aje-blue to-aje-green text-white rounded-lg hover:shadow-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
        >
          {uploading ? <Loader className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />}
          {uploading ? 'Cargando...' : 'Subir PDF'}
        </button>
      </div>
    </motion.div>
  );
};

export default PdfUpload;
