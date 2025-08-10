import React, { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, X, Image as ImageIcon, Loader } from 'lucide-react';
import { motion } from 'framer-motion';
import { chatbotAPI } from '@/services/api';
import toast from 'react-hot-toast';

interface ProductImagesUploadProps {
  onClose?: () => void;
}

const ProductImagesUpload: React.FC<ProductImagesUploadProps> = ({ onClose }) => {
  const [uploading, setUploading] = useState(false);
  const [files, setFiles] = useState<File[]>([]);

  const onDrop = useCallback((acceptedFiles: File[]) => {
    const imgs = acceptedFiles.filter((f) => f.type.startsWith('image/') || /\.(png|jpg|jpeg|gif|bmp)$/i.test(f.name));
    setFiles((prev) => [...prev, ...imgs]);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'image/*': ['.png', '.jpg', '.jpeg', '.gif', '.bmp'] },
    maxSize: 50 * 1024 * 1024, // 50MB per file
    multiple: true,
  });

  const handleUpload = async () => {
    if (files.length === 0) return;
    setUploading(true);
    try {
      const result = await chatbotAPI.uploadImages(files);
      toast.success(`${files.length} imagen(es) cargada(s). Procesando...`);
      void chatbotAPI.getProcessingStatus(result.task_id).catch(() => {});
      setFiles([]);
      onClose?.();
    } catch (error: any) {
      toast.error(`Error al cargar imágenes: ${error.message}`);
    } finally {
      setUploading(false);
    }
  };

  const removeFile = (index: number) => {
    setFiles((prev) => prev.filter((_, i) => i !== index));
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-white rounded-xl border border-gray-200 p-4"
    >
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-base font-semibold text-gray-800">Cargar imágenes de productos</h3>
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
        <p className="text-gray-700 font-medium">Arrastra y suelta imágenes aquí, o haz clic para seleccionar</p>
        <p className="text-sm text-gray-500 mt-1">PNG, JPG, JPEG, GIF, BMP (máx. 50MB c/u)</p>
      </div>

      {files.length > 0 && (
        <div className="mt-4 space-y-2">
          <p className="text-sm font-medium text-gray-700">Seleccionadas: {files.length}</p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
            {files.map((file, index) => (
              <div key={index} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                <div className="flex items-center gap-3">
                  <ImageIcon className="w-6 h-6 text-blue-500" />
                  <div>
                    <p className="text-sm font-medium text-gray-800 line-clamp-1">{file.name}</p>
                    <p className="text-xs text-gray-500">{(file.size / 1024 / 1024).toFixed(2)} MB</p>
                  </div>
                </div>
                <button onClick={() => removeFile(index)} className="p-1 hover:bg-gray-200 rounded-lg">
                  <X className="w-4 h-4 text-gray-600" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="mt-4 flex justify-end">
        <button
          onClick={handleUpload}
          disabled={files.length === 0 || uploading}
          className="px-4 py-2 bg-gradient-to-r from-aje-blue to-aje-green text-white rounded-lg hover:shadow-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
        >
          {uploading ? <Loader className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />}
          {uploading ? 'Cargando...' : 'Subir imágenes'}
        </button>
      </div>
    </motion.div>
  );
};

export default ProductImagesUpload;
