import React from 'react';
import { motion } from 'framer-motion';
import { HelpCircle, TrendingUp, Package, Globe } from 'lucide-react';

interface SuggestedQuestionsProps {
  onSelect: (question: string) => void;
}

const SuggestedQuestions: React.FC<SuggestedQuestionsProps> = ({ onSelect }) => {
  const suggestions = [
    {
      icon: <Globe className="w-5 h-5" />,
      question: '¿Cuál es la estrategia de internacionalización de AJE Group?',
      category: 'Estrategia',
    },
    {
      icon: <Package className="w-5 h-5" />,
      question: '¿Qué productos ofrece AJE en el mercado colombiano?',
      category: 'Productos',
    },
    {
      icon: <TrendingUp className="w-5 h-5" />,
      question: '¿Cómo ha sido la evolución de AJE en Latinoamérica?',
      category: 'Historia',
    },
    {
      icon: <HelpCircle className="w-5 h-5" />,
      question: '¿Cuáles son las principales marcas de bebidas de AJE?',
      category: 'Marcas',
    },
  ];

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mt-6">
      {suggestions.map((item, index) => (
        <motion.button
          key={index}
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: index * 0.1 }}
          onClick={() => onSelect(item.question)}
          className="group flex items-start gap-3 p-4 bg-white hover:bg-gray-50 rounded-xl border border-gray-200 hover:border-aje-blue transition-all text-left"
        >
          <div className="p-2 bg-gray-100 group-hover:bg-aje-blue/10 rounded-lg transition-colors">
            <div className="text-gray-600 group-hover:text-aje-blue transition-colors">
              {item.icon}
            </div>
          </div>
          <div className="flex-1">
            <span className="text-xs font-medium text-aje-blue uppercase tracking-wider">
              {item.category}
            </span>
            <p className="text-sm text-gray-700 mt-1 group-hover:text-gray-900 transition-colors">
              {item.question}
            </p>
          </div>
        </motion.button>
      ))}
    </div>
  );
};

export default SuggestedQuestions;

