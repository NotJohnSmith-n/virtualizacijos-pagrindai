import { useState, type ImgHTMLAttributes } from 'react'

export default function FadeImg({ className = '', ...props }: ImgHTMLAttributes<HTMLImageElement>) {
  const [loaded, setLoaded] = useState(false)
  return (
    <img
      {...props}
      className={`fade ${loaded ? 'in' : ''} ${className}`}
      onLoad={() => setLoaded(true)}
    />
  )
}