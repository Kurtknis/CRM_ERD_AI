import { useState, useEffect } from 'react';
import { inventoryAPI, salesAPI } from '../utils/api';
import toast from 'react-hot-toast';
import { TrashIcon, PlusIcon, MinusIcon } from '@heroicons/react/24/outline';
import { formatRupiah } from '../utils/currency';

const POSPage = () => {
  const [products, setProducts] = useState([]);
  const [cart, setCart] = useState([]);
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [customerName, setCustomerName] = useState('');
  const [paymentMethod, setPaymentMethod] = useState('cash');
  const [loading, setLoading] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const categories = ['all', 'burger', 'drink', 'side', 'dessert'];
  const TAX_RATE = 0.10;

  useEffect(() => {
    fetchProducts();
  }, []);

  const fetchProducts = async () => {
    setLoading(true);
    try {
      const response = await inventoryAPI.getProducts({ is_active: true });
      setProducts(Array.isArray(response.data) ? response.data : []);
    } catch (error) {
      toast.error('Failed to load products');
    } finally {
      setLoading(false);
    }
  };

  const filteredProducts = selectedCategory === 'all'
    ? products
    : products.filter(p => p.category === selectedCategory);

  const addToCart = (product) => {
    const existingItem = cart.find(item => item.product_id === product.id);

    if (existingItem) {
      if (existingItem.quantity >= product.stock_quantity) {
        toast.error(`Only ${product.stock_quantity} available in stock`);
        return;
      }
      setCart(cart.map(item =>
        item.product_id === product.id
          ? { ...item, quantity: item.quantity + 1 }
          : item
      ));
    } else {
      if (product.stock_quantity < 1) {
        toast.error('Product out of stock');
        return;
      }
      setCart([...cart, {
        product_id: product.id,
        name: product.name,
        price: Number(product.price || 0),
        quantity: 1,
        stock_quantity: product.stock_quantity
      }]);
    }
  };

  const updateQuantity = (productId, newQuantity) => {
    const item = cart.find(i => i.product_id === productId);

    if (newQuantity < 1) {
      removeFromCart(productId);
      return;
    }

    if (newQuantity > item.stock_quantity) {
      toast.error(`Only ${item.stock_quantity} available in stock`);
      return;
    }

    setCart(cart.map(item =>
      item.product_id === productId
        ? { ...item, quantity: newQuantity }
        : item
    ));
  };

  const removeFromCart = (productId) => {
    setCart(cart.filter(item => item.product_id !== productId));
  };

  const clearCart = () => {
    setCart([]);
    setCustomerName('');
  };

  const subtotal = cart.reduce((sum, item) => sum + (Number(item.price || 0) * Number(item.quantity || 0)), 0);
  const taxAmount = subtotal * TAX_RATE;
  const grandTotal = subtotal + taxAmount;

  const handleCheckout = async () => {
    if (isSubmitting) {
      return;
    }

    if (cart.length === 0) {
      toast.error('Cart is empty');
      return;
    }

    setIsSubmitting(true);

    try {
      const saleData = {
        items: cart.map(item => ({
          product_id: item.product_id,
          quantity: item.quantity
        })),
        customer_name: customerName || null,
        payment_method: paymentMethod,
        discount_amount: 0
      };

      console.log("Submitting sale:", saleData);
      const response = await salesAPI.createSale(saleData);

      toast.success(response.data?.message || 'Sale completed successfully');
      clearCart();
      await fetchProducts();
    } catch (error) {
      toast.error(error.response?.data?.message || error.userMessage || 'Checkout failed');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Point of Sale</h1>
        <p className="mt-1 text-gray-600 dark:text-gray-400">Process customer orders and transactions</p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <div className="flex gap-2 overflow-x-auto pb-2">
            {categories.map(category => (
              <button
                key={category}
                onClick={() => setSelectedCategory(category)}
                className={`whitespace-nowrap rounded-xl px-4 py-2 text-sm font-medium capitalize transition ${
                  selectedCategory === category
                    ? 'bg-slate-950 text-white dark:bg-white dark:text-slate-950'
                    : 'bg-white text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50 dark:bg-slate-950 dark:text-slate-300 dark:ring-slate-800 dark:hover:bg-slate-900'
                }`}
              >
                {category}
              </button>
            ))}
          </div>

          <div className="grid grid-cols-2 gap-4 md:grid-cols-3">
            {loading ? (
              <div className="col-span-full flex justify-center py-12">
                <div className="h-12 w-12 animate-spin rounded-full border-b-2 border-primary-600"></div>
              </div>
            ) : filteredProducts.length === 0 ? (
              <div className="col-span-full py-12 text-center text-gray-500">
                No products available
              </div>
            ) : (
              filteredProducts.map(product => (
                <button
                  key={product.id}
                  onClick={() => addToCart(product)}
                  disabled={product.stock_quantity < 1 || isSubmitting}
                  className={`rounded-2xl border p-4 text-left transition ${
                    product.stock_quantity < 1
                      ? 'cursor-not-allowed border-slate-200 bg-slate-100 opacity-50 dark:border-slate-800 dark:bg-slate-900'
                      : 'border-slate-200 bg-white shadow-sm hover:-translate-y-0.5 hover:border-slate-300 hover:shadow-md dark:border-slate-800 dark:bg-slate-950 dark:hover:bg-slate-900'
                  }`}
                >
                  <h3 className="mb-1 text-sm font-semibold text-gray-900 dark:text-white">
                    {product.name}
                  </h3>
                  <p className="text-lg font-bold text-primary-600 dark:text-primary-400">
                    {formatRupiah(product.price)}
                  </p>
                  <p className={`mt-2 text-xs ${product.is_low_stock ? 'text-rose-500' : 'text-gray-500'}`}>
                    Stock: {product.stock_quantity}
                  </p>
                </button>
              ))
            )}
          </div>
        </div>

        <div>
          <div className="sticky top-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-950">
            <h2 className="mb-4 text-xl font-bold text-gray-900 dark:text-white">Current Order</h2>

            <div className="mb-4">
              <label className="mb-2 block text-sm font-medium text-gray-700 dark:text-gray-300">
                Customer Name (Optional)
              </label>
              <input
                type="text"
                value={customerName}
                onChange={(e) => setCustomerName(e.target.value)}
                disabled={isSubmitting}
                placeholder="Enter customer name"
                className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary-500 dark:border-gray-600 dark:bg-gray-700 dark:text-white"
              />
            </div>

            <div className="mb-4 max-h-64 space-y-3 overflow-y-auto">
              {cart.length === 0 ? (
                <p className="py-8 text-center text-gray-500">Cart is empty</p>
              ) : (
                cart.map(item => (
                  <div key={item.product_id} className="flex items-center justify-between rounded-xl bg-slate-50 p-3 dark:bg-slate-900">
                    <div className="flex-1">
                      <p className="text-sm font-medium text-gray-900 dark:text-white">{item.name}</p>
                      <p className="text-sm text-gray-600 dark:text-gray-400">{formatRupiah(item.price)} each</p>
                    </div>
                    <div className="flex items-center gap-2">
                      <button onClick={() => updateQuantity(item.product_id, item.quantity - 1)} disabled={isSubmitting} className="rounded bg-gray-200 p-1 hover:bg-gray-300 disabled:cursor-not-allowed disabled:opacity-50 dark:bg-gray-700 dark:hover:bg-gray-600">
                        <MinusIcon className="h-4 w-4" />
                      </button>
                      <span className="w-8 text-center font-semibold">{item.quantity}</span>
                      <button onClick={() => updateQuantity(item.product_id, item.quantity + 1)} disabled={isSubmitting} className="rounded bg-gray-200 p-1 hover:bg-gray-300 disabled:cursor-not-allowed disabled:opacity-50 dark:bg-gray-700 dark:hover:bg-gray-600">
                        <PlusIcon className="h-4 w-4" />
                      </button>
                      <button onClick={() => removeFromCart(item.product_id)} disabled={isSubmitting} className="rounded bg-rose-100 p-1 text-rose-600 hover:bg-rose-200 disabled:cursor-not-allowed disabled:opacity-50 dark:bg-rose-900/20 dark:hover:bg-rose-900/40">
                        <TrashIcon className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>

            <div className="mb-4">
              <label className="mb-2 block text-sm font-medium text-gray-700 dark:text-gray-300">
                Payment Method
              </label>
              <select
                value={paymentMethod}
                onChange={(e) => setPaymentMethod(e.target.value)}
                disabled={isSubmitting}
                className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-primary-500 dark:border-gray-600 dark:bg-gray-700 dark:text-white"
              >
                <option value="cash">Cash</option>
                <option value="card">Card</option>
                <option value="digital">Digital Wallet</option>
              </select>
            </div>

            <div className="mb-4 space-y-2 border-t border-gray-200 pt-4 dark:border-gray-700">
              <div className="flex justify-between text-sm">
                <span className="text-gray-600 dark:text-gray-400">Subtotal:</span>
                <span className="font-medium text-gray-900 dark:text-white">{formatRupiah(subtotal)}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-gray-600 dark:text-gray-400">Tax (10%):</span>
                <span className="font-medium text-gray-900 dark:text-white">{formatRupiah(taxAmount)}</span>
              </div>
              <div className="flex justify-between border-t border-gray-200 pt-2 text-lg font-bold dark:border-gray-700">
                <span className="text-gray-900 dark:text-white">Total:</span>
                <span className="text-primary-600 dark:text-primary-400">{formatRupiah(grandTotal)}</span>
              </div>
            </div>

            <div className="space-y-2">
              <button onClick={handleCheckout} disabled={cart.length === 0 || isSubmitting} className="w-full rounded-lg bg-primary-600 py-3 font-semibold text-white transition hover:bg-primary-700 disabled:cursor-not-allowed disabled:opacity-50">
                {isSubmitting ? 'Processing...' : 'Complete Sale'}
              </button>
              <button onClick={clearCart} disabled={cart.length === 0 || isSubmitting} className="w-full rounded-lg bg-gray-200 py-3 font-semibold text-gray-700 transition hover:bg-gray-300 disabled:cursor-not-allowed disabled:opacity-50 dark:bg-gray-700 dark:text-gray-300 dark:hover:bg-gray-600">
                Clear Cart
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default POSPage;
