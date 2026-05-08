function EmployeeSkeletonRows() {
  return Array.from({ length: 5 }, (_, index) => (
    <tr key={index}>
      <td><span className="skeleton-line wide" /></td>
      <td><span className="skeleton-line" /></td>
      <td><span className="skeleton-line" /></td>
      <td><span className="skeleton-line" /></td>
      <td><span className="skeleton-line short" /></td>
      <td><span className="skeleton-line" /></td>
    </tr>
  ))
}

function StatusPill({ value }) {
  return <span className={`status-pill status-${value.replace(' ', '-')}`}>{value}</span>
}

export default function EmployeeTable({ employees, loading, onEdit, onDelete }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Employee</th>
            <th>Department</th>
            <th>Role</th>
            <th>Contact</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {loading ? <EmployeeSkeletonRows /> : employees.length === 0 ? (
            <tr>
              <td className="empty-cell" colSpan="6">
                <strong>No employees found</strong>
                <span>Create a new employee record or adjust the current filters.</span>
              </td>
            </tr>
          ) : employees.map((employee) => (
            <tr key={employee.id}>
              <td>
                <strong>{employee.full_name}</strong>
                <span>{employee.employee_code}</span>
              </td>
              <td>{employee.department}</td>
              <td>{employee.role}</td>
              <td>
                <strong>{employee.email || '-'}</strong>
                <span>{employee.phone || 'No phone'}</span>
              </td>
              <td><StatusPill value={employee.status} /></td>
              <td>
                <div className="action-row">
                  <button className="ghost-button" type="button" onClick={() => onEdit(employee)}>Edit</button>
                  <button className="danger-button" type="button" onClick={() => onDelete(employee)}>Delete</button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
