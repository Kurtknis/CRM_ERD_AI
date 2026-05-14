import { useState, useEffect } from 'react';
import { procurementAPI } from '../utils/api';
import toast from 'react-hot-toast';
import { formatRupiah } from '../utils/currency';

const safeNumber = (value) => {
  const number = Number(value || 0);
  return Number.isFinite(number) ? number : 0;
};

const normalizePurchaseRequest = (request) => {
  const firstItem = Array.isArray(request?.items) ? request.items[0] : null;
  const quantity = safeNumber(
    request?.quantity ??
      request?.quantity_requested ??
      firstItem?.quantity_requested ??
      firstItem?.quantity_ordered
  );
  const unitPrice = safeNumber(
    request?.unit_price ??
      request?.unit_cost ??
      firstItem?.unit_cost
  );
  const totalCost = safeNumber(
    request?.total_cost ??
      request?.subtotal ??
      request?.actual_total ??
      request?.estimated_total ??
      firstItem?.total_cost ??
      quantity * unitPrice
  );

  return {
    id: request?.id,
    pr_number: request?.pr_number || '-',
    product_name: request?.product_name || firstItem?.product_name || firstItem?.item_name || request?.title || '-',
    vendor_name: request?.vendor_name || request?.vendor?.name || request?.supplier_name || '-',
    quantity,
    unit_price: unitPrice,
    subtotal: safeNumber(request?.subtotal ?? firstItem?.subtotal ?? totalCost),
    total_cost: totalCost,
    monthly_spend: safeNumber(request?.monthly_spend),
    procurement_value: safeNumber(request?.procurement_value ?? totalCost),
    supplier_payments: safeNumber(request?.supplier_payments),
    status: request?.status || 'unknown'
  };
};

const ProcurementPage = () => {
  const [purchaseRequests, setPurchaseRequests] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchPurchaseRequests();
  }, []);

  const fetchPurchaseRequests = async () => {
    setLoading(true);
    try {
      const response = await procurementAPI.getPurchaseRequests();
      const records = Array.isArray(response.data?.purchase_requests)
        ? response.data.purchase_requests
        : Array.isArray(response.data)
          ? response.data
          : [];
      setPurchaseRequests(records.map(normalizePurchaseRequest));
    } catch (error) {
      setPurchaseRequests([]);
      toast.error('Failed to load purchase requests');
    } finally {
      setLoading(false);
    }
  };

  const handleApprove = async (id) => {
    if (!id) return;

    try {
      await procurementAPI.approvePurchaseRequest(id);
      toast.success('Purchase request approved');
      fetchPurchaseRequests();
    } catch (error) {
      toast.error('Failed to approve request');
    }
  };

  const handleReject = async (id) => {
    if (!id) return;

    const notes = prompt('Rejection reason:');
    if (!notes) return;

    try {
      await procurementAPI.rejectPurchaseRequest(id, notes);
      toast.success('Purchase request rejected');
      fetchPurchaseRequests();
    } catch (error) {
      toast.error('Failed to reject request');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Procurement Management</h1>
        <p className="text-gray-600 dark:text-gray-400 mt-1">Manage purchase requests and vendor relationships</p>
      </div>

      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-950">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-slate-50 dark:bg-slate-900">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase">PR Number</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase">Product</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase">Vendor</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-300 uppercase">Quantity</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-300 uppercase">Unit Price</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-300 uppercase">Total Cost</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase">Status</th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-300 uppercase">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
              {loading ? (
                <tr>
                  <td colSpan="8" className="px-6 py-12 text-center">
                    <div className="flex justify-center">
                      <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
                    </div>
                  </td>
                </tr>
              ) : Array.isArray(purchaseRequests) && purchaseRequests.length > 0 ? (
                purchaseRequests.map((pr, index) => (
                  <tr key={pr.id || `${pr.pr_number}-${index}`} className="transition hover:bg-slate-50 dark:hover:bg-slate-900/70">
                    <td className="px-6 py-4 whitespace-nowrap font-medium text-gray-900 dark:text-white">{pr.pr_number}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 dark:text-white">{pr.product_name}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-400">{pr.vendor_name}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm text-gray-900 dark:text-white">{safeNumber(pr.quantity).toFixed(0)}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm text-gray-900 dark:text-white">{formatRupiah(pr.unit_price)}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-semibold text-gray-900 dark:text-white">{formatRupiah(pr.total_cost)}</td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span className={`px-2 py-1 text-xs font-medium rounded-full capitalize ${
                        pr.status === 'pending' || pr.status === 'submitted' ? 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/20 dark:text-yellow-300' :
                        pr.status === 'approved' || pr.status === 'completed' || pr.status === 'delivered' ? 'bg-green-100 text-green-800 dark:bg-green-900/20 dark:text-green-300' :
                        pr.status === 'rejected' || pr.status === 'cancelled' ? 'bg-red-100 text-red-800 dark:bg-red-900/20 dark:text-red-300' :
                        'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300'
                      }`}>
                        {pr.status}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                      {(pr.status === 'pending' || pr.status === 'submitted') && (
                        <div className="flex justify-end gap-2">
                          <button
                            onClick={() => handleApprove(pr.id)}
                            className="text-green-600 hover:text-green-900 dark:text-green-400 dark:hover:text-green-300"
                          >
                            Approve
                          </button>
                          <button
                            onClick={() => handleReject(pr.id)}
                            className="text-red-600 hover:text-red-900 dark:text-red-400 dark:hover:text-red-300"
                          >
                            Reject
                          </button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="8" className="px-6 py-12 text-center text-sm text-gray-500 dark:text-gray-400">
                    No procurement records available
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default ProcurementPage;
