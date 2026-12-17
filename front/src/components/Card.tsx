import React from "react";

interface CardProps {
  children: React.ReactNode;
  title?: string;
  image?: string;
  hover?: boolean;
  padding?: "sm" | "md" | "lg";
  onClick?: () => void;
}

export default function Card({
  children,
  title,
  image,
  hover = true,
  padding = "md",
  onClick,
}: CardProps) {
  const paddingClasses = {
    sm: "p-3",
    md: "p-5",
    lg: "p-7",
  };

  const hoverClass = hover
    ? "hover:shadow-xl hover:-translate-y-1 cursor-pointer"
    : "";

  return (
    <div
      onClick={onClick}
      className={`bg-white rounded-xl shadow-md transition-all duration-300 overflow-hidden ${hoverClass}`}
    >
      {/* تصویر کارت */}
      {image && (
        <div className="w-full h-48 overflow-hidden">
          <img
            src={image}
            alt={title || "تصویر کارت"}
            className="w-full h-full object-cover"
          />
        </div>
      )}

      {/* محتوای کارت */}
      <div className={paddingClasses[padding]}>
        {/* عنوان */}
        {title && (
          <h3 className="text-xl font-bold text-gray-800 mb-3">{title}</h3>
        )}

        {/* محتوا */}
        {children}
      </div>
    </div>
  );
}
