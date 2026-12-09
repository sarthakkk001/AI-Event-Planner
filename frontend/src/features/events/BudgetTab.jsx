import React, { useState } from "react";
import { AlertTriangle, Plus, Receipt, Sparkles, Trash2 } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import api, { extractErrorMessage } from "../../services/api";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { formatCurrencyExact, formatDate } from "../../utils/format";

export default function BudgetTab({ plan, onRefresh }) {
  const { canManageEvents } = useAuth();
  const toast = useToast();
  const { event, budget, latest_ai_run } = plan;

  const [showExpenseForm, setShowExpenseForm] = useState(false);
  const [expenseForm, setExpenseForm] = useState({
    name: "",
    category_id: budget.categories[0]?.id || "",
    amount: "",
    vendor_name: "",
    incurred_date: new Date().toISOString().slice(0, 10),
    description: "",
  });

  const [showItemForm, setShowItemForm] = useState(false);
  const [itemForm, setItemForm] = useState({
    name: "",
    category_id: budget.categories[0]?.id || "",
    quantity: 1,
    unit_cost: "",
    description: "",
  });

  const currency = budget.currency || "USD";
  const isOverBudget = budget.actual_spent > budget.total_budget && budget.total_budget > 0;
  const recommendations = latest_ai_run?.workhorse_output?.cost_optimization_recommendations || [];

  const handleAddExpense = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/events/${event.id}/budget`, {
        kind: "expense",
        name: expenseForm.name,
        category_id: expenseForm.category_id ? Number(expenseForm.category_id) : null,
        amount: Number(expenseForm.amount),
        vendor_name: expenseForm.vendor_name,
        incurred_date: expenseForm.incurred_date,
        description: expenseForm.description,
      });
      toast.success("Actual Expense Recorded");
      setShowExpenseForm(false);
      setExpenseForm({
        name: "",
        category_id: budget.categories[0]?.id || "",
        amount: "",
        vendor_name: "",
        incurred_date: new Date().toISOString().slice(0, 10),
        description: "",
      });
      onRefresh();
    } catch (err) {
      toast.error("Failed to record expense", extractErrorMessage(err));
    }
  };

  const handleAddItem = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/events/${event.id}/budget`, {
        kind: "item",
        name: itemForm.name,
        category_id: itemForm.category_id ? Number(itemForm.category_id) : null,
        quantity: Number(itemForm.quantity),
        unit_cost: Number(itemForm.unit_cost),
        description: itemForm.description,
      });
      toast.success("Budget Item Added");
      setShowItemForm(false);
      setItemForm({ name: "", category_id: budget.categories[0]?.id || "", quantity: 1, unit_cost: "", description: "" });
      onRefresh();
    } catch (err) {
      toast.error("Failed to add item", extractErrorMessage(err));
    }
  };

  const handleDeleteExpense = async (id) => {
    try {
      await api.delete(`/expenses/${id}`);
      toast.success("Expense Deleted");
      onRefresh();
    } catch (err) {
      toast.error("Delete failed", extractErrorMessage(err));
    }
  };

  const handleDeleteItem = async (id) => {
    try {
      await api.delete(`/budget-items/${id}`);
      toast.success("Line Item Deleted");
      onRefresh();
    } catch (err) {
      toast.error("Delete failed", extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      {isOverBudget && (
        <div className="flex items-center gap-3 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          <AlertTriangle className="h-5 w-5 shrink-0 text-rose-600" />
          <div>
            <p className="font-semibold">Budget Overrun Alert</p>
            <p className="text-xs">
              Actual expenses ({formatCurrencyExact(budget.actual_spent, currency)}) have exceeded
              the approved budget ceiling ({formatCurrencyExact(budget.total_budget, currency)}).
            </p>
          </div>
        </div>
      )}

      {/* Summary Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
        <div className="enterprise-card p-4">
          <p className="text-xs text-slate-500">Total Ceiling Budget</p>
          <p className="mt-1.5 text-xl font-bold text-slate-900">
            {formatCurrencyExact(budget.total_budget, currency)}
          </p>
        </div>
        <div className="enterprise-card p-4">
          <p className="text-xs text-slate-500">AI Estimated Cost</p>
          <p className="mt-1.5 text-xl font-bold text-blue-700">
            {formatCurrencyExact(budget.estimated_total, currency)}
          </p>
        </div>
        <div className="enterprise-card p-4">
          <p className="text-xs text-slate-500">Actual Expenses Spent</p>
          <p className={`mt-1.5 text-xl font-bold ${isOverBudget ? "text-rose-600" : "text-violet-700"}`}>
            {formatCurrencyExact(budget.actual_spent, currency)}
          </p>
        </div>
        <div className="enterprise-card p-4">
          <p className="text-xs text-slate-500">Remaining Funds</p>
          <p
            className={`mt-1.5 text-xl font-bold ${
              budget.remaining_budget < 0 ? "text-rose-600" : "text-emerald-600"
            }`}
          >
            {formatCurrencyExact(budget.remaining_budget, currency)}
          </p>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="enterprise-card p-5">
          <h3 className="mb-3 text-sm font-semibold text-slate-900">Category Allocation</h3>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={budget.categories}
                  dataKey="allocated_amount"
                  nameKey="name"
                  innerRadius={50}
                  outerRadius={85}
                  paddingAngle={2}
                >
                  {budget.categories.map((c, idx) => (
                    <Cell key={idx} fill={c.color || "#3B82F6"} />
                  ))}
                </Pie>
                <Tooltip formatter={(val) => formatCurrencyExact(val, currency)} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="enterprise-card p-5">
          <h3 className="mb-3 text-sm font-semibold text-slate-900">Estimated vs Actual by Category</h3>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={budget.categories}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 10 }} />
                <Tooltip formatter={(val) => formatCurrencyExact(val, currency)} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="allocated_amount" name="Allocated" fill="#3B82F6" radius={[4, 4, 0, 0]} />
                <Bar dataKey="actual_spent" name="Actual Spent" fill="#7C3AED" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Workhorse Cost Optimizations */}
      {recommendations.length > 0 && (
        <div className="enterprise-card border-violet-200/80 bg-violet-50/30 p-5">
          <div className="flex items-center gap-2 text-sm font-semibold text-violet-900">
            <Sparkles className="h-4 w-4 text-violet-600" />
            Workhorse Cost Optimization Insights
          </div>
          <ul className="mt-2.5 grid grid-cols-1 gap-2 sm:grid-cols-3">
            {recommendations.map((r, i) => (
              <li key={i} className="rounded-lg border border-violet-200 bg-white p-3 text-xs text-slate-700">
                {r}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Line Items Table */}
      <div className="enterprise-card overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 p-5">
          <div>
            <h3 className="text-sm font-semibold text-slate-900">Itemized Budget Plan</h3>
            <p className="text-xs text-slate-500">Line-item estimates and alternative suggestions</p>
          </div>
          {canManageEvents && (
            <button onClick={() => setShowItemForm((s) => !s)} className="enterprise-btn-secondary">
              <Plus className="h-4 w-4" />
              Add Budget Item
            </button>
          )}
        </div>

        {showItemForm && (
          <form onSubmit={handleAddItem} className="grid grid-cols-1 gap-3 border-b border-slate-100 bg-slate-50 p-4 sm:grid-cols-5">
            <input
              required
              value={itemForm.name}
              onChange={(e) => setItemForm({ ...itemForm, name: e.target.value })}
              placeholder="Line item name"
              className="enterprise-input sm:col-span-2"
            />
            <select
              value={itemForm.category_id}
              onChange={(e) => setItemForm({ ...itemForm, category_id: e.target.value })}
              className="enterprise-input"
            >
              {budget.categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
            <input
              type="number"
              min={1}
              value={itemForm.quantity}
              onChange={(e) => setItemForm({ ...itemForm, quantity: e.target.value })}
              placeholder="Qty"
              className="enterprise-input"
            />
            <input
              type="number"
              min={0}
              step="0.01"
              required
              value={itemForm.unit_cost}
              onChange={(e) => setItemForm({ ...itemForm, unit_cost: e.target.value })}
              placeholder="Unit cost"
              className="enterprise-input"
            />
            <div className="flex justify-end gap-2 sm:col-span-5">
              <button type="button" onClick={() => setShowItemForm(false)} className="enterprise-btn-secondary">
                Cancel
              </button>
              <button type="submit" className="enterprise-btn-primary">
                Save Line Item
              </button>
            </div>
          </form>
        )}

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 uppercase">
              <tr>
                <th className="px-4 py-3">Item &amp; Optimization</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3">Qty</th>
                <th className="px-4 py-3">Estimated</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {budget.items.map((item) => (
                <tr key={item.id}>
                  <td className="px-4 py-3">
                    <p className="font-semibold text-slate-900">{item.name}</p>
                    {item.cost_optimization_note && (
                      <p className="mt-0.5 text-[11px] text-blue-700">Tip: {item.cost_optimization_note}</p>
                    )}
                  </td>
                  <td className="px-4 py-3 text-slate-600">{item.category_name}</td>
                  <td className="px-4 py-3 text-slate-600">{item.quantity}</td>
                  <td className="px-4 py-3 font-semibold text-slate-900">
                    {formatCurrencyExact(item.estimated_cost, currency)}
                  </td>
                  <td className="px-4 py-3 text-right">
                    {canManageEvents && (
                      <button
                        onClick={() => handleDeleteItem(item.id)}
                        className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Actual Expenses Ledger */}
      <div className="enterprise-card overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 p-5">
          <div className="flex items-center gap-2">
            <Receipt className="h-4 w-4 text-violet-600" />
            <h3 className="text-sm font-semibold text-slate-900">Actual Expense Ledger</h3>
          </div>
          {canManageEvents && (
            <button onClick={() => setShowExpenseForm((s) => !s)} className="enterprise-btn-primary">
              <Plus className="h-4 w-4" />
              Record Actual Expense
            </button>
          )}
        </div>

        {showExpenseForm && (
          <form onSubmit={handleAddExpense} className="grid grid-cols-1 gap-3 border-b border-slate-100 bg-slate-50 p-4 sm:grid-cols-5">
            <input
              required
              value={expenseForm.name}
              onChange={(e) => setExpenseForm({ ...expenseForm, name: e.target.value })}
              placeholder="Expense description"
              className="enterprise-input sm:col-span-2"
            />
            <select
              value={expenseForm.category_id}
              onChange={(e) => setExpenseForm({ ...expenseForm, category_id: e.target.value })}
              className="enterprise-input"
            >
              {budget.categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
            <input
              type="number"
              min={0}
              step="0.01"
              required
              value={expenseForm.amount}
              onChange={(e) => setExpenseForm({ ...expenseForm, amount: e.target.value })}
              placeholder="Amount"
              className="enterprise-input"
            />
            <input
              value={expenseForm.vendor_name}
              onChange={(e) => setExpenseForm({ ...expenseForm, vendor_name: e.target.value })}
              placeholder="Vendor name"
              className="enterprise-input"
            />
            <div className="flex justify-end gap-2 sm:col-span-5">
              <button type="button" onClick={() => setShowExpenseForm(false)} className="enterprise-btn-secondary">
                Cancel
              </button>
              <button type="submit" className="enterprise-btn-primary">
                Record Expense
              </button>
            </div>
          </form>
        )}

        {budget.actual_expenses.length > 0 ? (
          <div className="divide-y divide-slate-100">
            {budget.actual_expenses.map((exp) => (
              <div key={exp.id} className="flex items-center justify-between px-5 py-3 text-xs">
                <div>
                  <p className="font-semibold text-slate-900">{exp.title}</p>
                  <p className="text-slate-500">
                    {exp.category_name || "General"} · {exp.vendor_name || "Direct"} ·{" "}
                    {formatDate(exp.incurred_date)}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="font-bold text-slate-900">
                    {formatCurrencyExact(exp.amount, currency)}
                  </span>
                  {canManageEvents && (
                    <button
                      onClick={() => handleDeleteExpense(exp.id)}
                      className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p className="p-6 text-center text-xs text-slate-500">No actual expenses recorded yet.</p>
        )}
      </div>
    </div>
  );
}
