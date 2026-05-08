export default function FormField({
  label,
  name,
  value,
  onChange,
  error,
  type = 'text',
  placeholder,
  required = false,
  children,
}) {
  return (
    <label className="form-field">
      <span>
        {label}
        {required && <b>*</b>}
      </span>
      {children || (
        <input
          className={error ? 'field field-error' : 'field'}
          name={name}
          type={type}
          value={value}
          onChange={onChange}
          placeholder={placeholder}
          aria-invalid={Boolean(error)}
        />
      )}
      {error && <small>{error}</small>}
    </label>
  )
}
