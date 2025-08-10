import React, { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, X, FileText, Image, Loader } from 'lucide-react';
import { motion } from 'framer-motion';
import { chatbotAPI } from '@/services/api';
import toast from 'react-hot-toast';

interface FileUploadProps {
  onClose: () => void;
}

const FileUpload: React.FC<FileUploadProps> = ({ onClose }) => {
  const [uploading, setUploading] = useState(false);
  const [files, setFiles] = useState<File[]>([]);

  const onDrop = useCallback((acceptedFiles: File[]) => {
    setFiles(acceptedFiles);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'image/*': ['.png', '.jpg', '.jpeg', '.gif', '.bmp'],
    },
    maxSize: 50 * 1024 * 1024, // 50MB
  });

  const handleUpload = async () => {
    if (files.length === 0) return;

    setUploading(true);
    
    try {
      for (const file of files) {
        if (file.type === 'application/pdf') {
          const result = await chatbotAPI.uploadPDF(file);
          toast.success(`PDF "${file.name}" cargado. Procesando...`);
          
          // Poll for status
          pollProcessingStatus(result.task_id);
        } else if (file.type.startsWith('image/')) {
          const result = await chatbotAPI.uploadImages([file]);
          toast.success(`Imagen "${file.name}" cargada. Procesando...`);
          
          // Poll for status
          pollProcessingStatus(result.task_id);
        }
      }
      
      setFiles([]);
      onClose();
    } catch (error: any) {
      toast.error(`Error al cargar archivo: ${error.message}`);
    } finally {
      setUploading(false);
    }
  };

  const pollProcessingStatus = async (taskId: string) => {
    const interval = setInterval(async () => {
      try {
        const status = await chatbotAPI.getProcessingStatus(taskId);
        
        if (status.status === 'completed') {
          clearInterval(interval);
          toast.success('Archivo procesado exitosamente');
        } else if (status.status === 'failed') {
          clearInterval(interval);
          toast.error(`Error procesando archivo: ${status.message}`);
        }
      } catch (error) {
        clearInterval(interval);
        console.error('Error checking status:', error);
      }
    }, 2000);

    // Stop polling after 2 minutes
    setTimeout(() => clearInterval(interval), 120000);
  };

  const removeFile = (index: number) => {
    setFiles(files.filter((_, i) => i !== index));
  };

  const getFileIcon = (file: File) => {
    if (file.type === 'application/pdf') {
      return <FileText className="w-8 h-8 text-red-500" />;
    } else if (file.type.startsWith('image/')) {
      return <Image className="w-8 h-8 text-blue-500" />;
    }
    return <FileText className="w-8 h-8 text-gray-500" />;
  };

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      exit={{ opacity: 0, scale: 0.95 }}
      className="bg-white rounded-xl border border-gray-200 p-4"
    >
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-800">Cargar Archivos</h3>
        <button
          onClick={onClose}
          className="p-1 hover:bg-gray-100 rounded-lg transition-colors"
        >
          <X className="w-5 h-5 text-gray-600" />
        </button>
      </div>

      <div
        {...getRootProps()}
        className={`border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors ${
          isDragActive 
            ? 'border-aje-blue bg-aje-blue/5' 
            : 'border-gray-300 hover:border-gray-400'
        }`}
      >
        <input {...getInputProps()} />
        <Upload className="w-12 h-12 mx-auto mb-4 text-gray-400" />
        <p className="text-gray-600 mb-2">
          {isDragActive
            ? 'Suelta los archivos aquí...'
            : 'Arrastra y suelta archivos aquí, o haz clic para seleccionar'}
        </p>
        <p className="text-sm text-gray-500">
          Soporta PDF e imágenes (máx. 50MB)
        </p>
      </div>

      {files.length > 0 && (
        <div className="mt-4 space-y-2">
          <h4 className="text-sm font-medium text-gray-700">Archivos seleccionados:</h4>
          {files.map((file, index) => (
            <div
              key={index}
              className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
            >
              <div className="flex items-center gap-3">
                {getFileIcon(file)}
                <div>
                  <p className="text-sm font-medium text-gray-800">{file.name}</p>
                  <p className="text-xs text-gray-500">
                    {(file.size / 1024 / 1024).toFixed(2)} MB
                  </p>
                </div>
              </div>
              <button
                onClick={() => removeFile(index)}
                className="p-1 hover:bg-gray-200 rounded-lg transition-colors"
              >
                <X className="w-4 h-4 text-gray-600" />
              </button>
            </div>
          ))}
        </div>
      )}

      {files.length > 0 && (
        <div className="mt-4 flex justify-end gap-2">
          <button
            onClick={onClose}
            className="px-4 py-2 text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
          >
            Cancelar
          </button>
          <button
            onClick={handleUpload}
            disabled={uploading}
            className="px-4 py-2 bg-gradient-to-r from-aje-blue to-aje-green text-white rounded-lg hover:shadow-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
          >
            {uploading ? (
              <>
                <Loader className="w-4 h-4 animate-spin" />
                Cargando...
              </>
            ) : (
              <>
                <Upload className="w-4 h-4" />
                Cargar Archivos
              </>
            )}
          </button>
        </div>
      )}
    </motion.div>
  );
};

export default FileUpload;

