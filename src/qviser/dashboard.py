"""Streamlit dashboard for Dhan portfolio holdings and ledger activity."""

import logging
from collections import defaultdict
from collections.abc import Mapping
from datetime import date, timedelta
from decimal import Decimal
from typing import cast

import streamlit as st
from dhanhq import DhanContext, dhanhq
from pydantic import ValidationError
from streamlit.errors import StreamlitSecretNotFoundError

from qviser.config import ConfigError, get_settings
from qviser.ledger import LedgerEntry, fetch_ledger
from qviser.portfolio import Holding, fetch_holdings
from qviser.token_manager import ensure_fresh_token

logger = logging.getLogger(__name__)

ACCOUNTS = ("Kamlesh", "Bharti")


def _account_credentials(account: str) -> tuple[str, str, bool] | None:
    """Read an account's Dhan credentials without exposing them to the UI."""
    if account == "Kamlesh":
        try:
            settings = get_settings()
        except ConfigError:
            return None
        return (
            settings.dhan_client_id,
            settings.dhan_access_token.get_secret_value(),
            True,
        )

    try:
        profiles = st.secrets["users"]
    except (KeyError, StreamlitSecretNotFoundError):
        return None

    if not isinstance(profiles, Mapping):
        return None
    profile = profiles.get(account)
    if not isinstance(profile, Mapping):
        return None

    client_id = profile.get("dhan_client_id")
    access_token = profile.get("dhan_access_token")
    if (
        not isinstance(client_id, str)
        or not client_id.strip()
        or not isinstance(access_token, str)
        or not access_token.strip()
    ):
        return None
    return client_id, access_token, False


def _clear_dashboard_data() -> None:
    st.session_state["dashboard_account"] = None
    st.session_state["dashboard_holdings"] = []
    st.session_state["dashboard_ledger"] = []
    st.session_state["dashboard_period"] = None


def _currency(value: Decimal) -> str:
    return f"₹{value:,.2f}"


def _holding_rows(holdings: list[Holding]) -> list[dict[str, object]]:
    return [
        {
            "Symbol": holding.trading_symbol,
            "Exchange": holding.exchange,
            "ISIN": holding.isin,
            "Quantity": holding.total_qty,
            "Available quantity": holding.available_qty,
            "Average cost": float(holding.avg_cost_price),
            "Cost basis": float(holding.avg_cost_price * holding.total_qty),
        }
        for holding in sorted(
            holdings,
            key=lambda item: item.avg_cost_price * item.total_qty,
            reverse=True,
        )
    ]


def _transaction_rows(entries: list[LedgerEntry]) -> list[dict[str, object]]:
    transactions = [entry for entry in entries if not entry.is_balance_row]
    return [
        {
            "Date": entry.voucher_date,
            "Description": entry.description,
            "Narration": entry.narration,
            "Exchange": entry.exchange,
            "Voucher": entry.voucher_number,
            "Debit": float(entry.debit),
            "Credit": float(entry.credit),
            "Running balance": float(entry.running_balance),
        }
        for entry in sorted(transactions, key=lambda item: item.voucher_date, reverse=True)
    ]


def _render_holdings(holdings: list[Holding]) -> None:
    st.header("Portfolio")

    total_cost = sum(
        (holding.avg_cost_price * holding.total_qty for holding in holdings),
        Decimal("0"),
    )
    total_quantity = sum(holding.total_qty for holding in holdings)
    available_quantity = sum(holding.available_qty for holding in holdings)

    with st.container(horizontal=True):
        st.metric("Holdings", len(holdings), border=True)
        st.metric("Total units", total_quantity, border=True)
        st.metric("Available units", available_quantity, border=True)
        st.metric(
            "Cost basis",
            _currency(total_cost),
            help="Average cost multiplied by held quantity; this is not current market value.",
            border=True,
        )

    st.caption(
        "Cost basis uses each holding's average cost and quantity. "
        "The holdings response does not include live market value or profit and loss."
    )

    if not holdings:
        st.info("No holdings were returned for this account.")
        return

    cost_by_exchange: defaultdict[str, Decimal] = defaultdict(Decimal)
    for holding in holdings:
        cost_by_exchange[holding.exchange or "UNKNOWN"] += (
            holding.avg_cost_price * holding.total_qty
        )
    exchanges = sorted(cost_by_exchange)
    leading_exchange = max(exchanges, key=cost_by_exchange.__getitem__)

    with st.container(border=True):
        st.subheader("Cost basis by exchange")
        st.echarts_chart(
            {
                "tooltip": {
                    "trigger": "axis",
                    "valueFormatter": "₹%,.2f",
                },
                "xAxis": {
                    "type": "category",
                    "data": exchanges,
                    "axisLabel": {"rotate": 20},
                },
                "yAxis": {"type": "value", "name": "Cost basis (INR)"},
                "series": [
                    {
                        "type": "bar",
                        "name": "Cost basis",
                        "data": [float(cost_by_exchange[name]) for name in exchanges],
                    }
                ],
            },
            height=300,
            alt=(
                f"Cost basis is highest on {leading_exchange} at "
                f"{_currency(cost_by_exchange[leading_exchange])}"
            ),
        )

    with st.container(border=True):
        st.subheader("Holdings details")
        st.dataframe(
            _holding_rows(holdings),
            column_config={
                "Average cost": st.column_config.NumberColumn(format="₹%.2f"),
                "Cost basis": st.column_config.NumberColumn(format="₹%.2f"),
            },
            hide_index=True,
            alt="Held securities, quantities, average costs, and cost basis",
        )


def _render_ledger(
    entries: list[LedgerEntry], period: tuple[date, date]
) -> None:
    st.header("Ledger")
    start_date, end_date = period
    transactions = [entry for entry in entries if not entry.is_balance_row]
    total_debit = sum((entry.debit for entry in transactions), Decimal("0"))
    total_credit = sum((entry.credit for entry in transactions), Decimal("0"))
    net_flow = total_credit - total_debit

    st.caption(f"Transactions from {start_date:%d %b %Y} to {end_date:%d %b %Y}")
    with st.container(horizontal=True):
        st.metric("Transactions", len(transactions), border=True)
        st.metric("Credits", _currency(total_credit), border=True)
        st.metric("Debits", _currency(total_debit), border=True)
        st.metric("Net cash flow", _currency(net_flow), border=True)

    if not transactions:
        st.info("No ledger transactions were returned for this period.")
        return

    daily_totals: defaultdict[date, dict[str, Decimal]] = defaultdict(
        lambda: {"Credits": Decimal("0"), "Debits": Decimal("0")}
    )
    for entry in transactions:
        daily_totals[entry.voucher_date]["Credits"] += entry.credit
        daily_totals[entry.voucher_date]["Debits"] += entry.debit

    dates = sorted(daily_totals)
    credit_series = [float(daily_totals[day]["Credits"]) for day in dates]
    debit_series = [-float(daily_totals[day]["Debits"]) for day in dates]
    with st.container(border=True):
        st.subheader("Daily cash flow")
        st.echarts_chart(
            {
                "legend": {},
                "tooltip": {"trigger": "axis", "valueFormatter": "₹%,.2f"},
                "xAxis": {"type": "category", "data": [day.isoformat() for day in dates]},
                "yAxis": {"type": "value", "name": "Amount (INR)"},
                "series": [
                    {"type": "bar", "name": "Credits", "data": credit_series},
                    {"type": "bar", "name": "Debits (outflow)", "data": debit_series},
                ],
            },
            height=320,
            alt=(
                f"Daily credits and debits from {start_date:%d %b %Y} to "
                f"{end_date:%d %b %Y}; net cash flow is {_currency(net_flow)}"
            ),
        )

    st.subheader("Transaction details")
    st.dataframe(
        _transaction_rows(entries),
        column_config={
            "Date": st.column_config.DateColumn(format="DD MMM YYYY"),
            "Debit": st.column_config.NumberColumn(format="₹%.2f"),
            "Credit": st.column_config.NumberColumn(format="₹%.2f"),
            "Running balance": st.column_config.NumberColumn(format="₹%.2f"),
        },
        hide_index=True,
        alt="Ledger transactions with debits, credits, and running balances",
    )


st.set_page_config(
    page_title="Qviser portfolio dashboard",
    page_icon=":material/account_balance_wallet:",
    layout="wide",
)

if "dashboard_account" not in st.session_state:
    _clear_dashboard_data()

st.title("Portfolio and ledger", icon=":material/account_balance_wallet:")
st.markdown("Review holdings and account activity for either configured Dhan profile.")

with st.sidebar:
    st.header("Account")
    selected_account = st.selectbox(
        "Switch user",
        options=ACCOUNTS,
        key="selected_account",
        on_change=_clear_dashboard_data,
    )
    st.caption("Switching accounts clears the previously loaded account data.")

credentials = _account_credentials(selected_account)
if credentials is None:
    st.warning(
        f"Dhan credentials are not configured for {selected_account}.",
        title="Account setup required",
    )
    with st.expander("Configure account credentials"):
        if selected_account == "Kamlesh":
            st.markdown(
                "Set `DHAN_CLIENT_ID` and `DHAN_ACCESS_TOKEN` in the project `.env` "
                "file as described in the README."
            )
        else:
            st.markdown(
                "Add Bharti's credentials to `.streamlit/secrets.toml`. Keep this "
                "file local and do not commit real credentials."
            )
            st.code(
                '[users.Bharti]\ndhan_client_id = "bharti_client_id"\n'
                'dhan_access_token = "bharti_access_token"',
                language="toml",
            )
else:
    st.caption(f"{selected_account}'s Dhan profile is configured.")

st.info("No broker request is made until you submit the form below.")
today = date.today()
with st.form("account_data_form"):
    from_column, to_column = st.columns(2)
    with from_column:
        from_date = st.date_input(
            "Ledger from",
            value=today - timedelta(days=30),
            max_value=today,
            key="ledger_from",
        )
    with to_column:
        to_date = st.date_input(
            "Ledger to",
            value=today,
            max_value=today,
            key="ledger_to",
        )
    submitted = st.form_submit_button(
        "Load portfolio and ledger",
        type="primary",
        width="stretch",
        disabled=credentials is None,
    )

if submitted:
    if not isinstance(from_date, date) or not isinstance(to_date, date):
        st.error("Choose both a start date and an end date.", title="Invalid date range")
    elif from_date > to_date:
        st.error("The start date must be on or before the end date.", title="Invalid date range")
    elif credentials is None:
        st.error("Configure this account's Dhan credentials before loading data.")
    else:
        _clear_dashboard_data()
        client_id, access_token, renew_token = credentials
        try:
            with st.spinner(f"Loading {selected_account}'s Dhan data..."):
                if renew_token:
                    access_token = ensure_fresh_token(get_settings())
                context = DhanContext(client_id, access_token)
                dhan = dhanhq(context)
                holdings = fetch_holdings(dhan)
                ledger_entries = fetch_ledger(dhan, from_date, to_date)
            st.session_state["dashboard_account"] = selected_account
            st.session_state["dashboard_holdings"] = holdings
            st.session_state["dashboard_ledger"] = ledger_entries
            st.session_state["dashboard_period"] = (from_date, to_date)
        except (OSError, RuntimeError, ValidationError):
            logger.exception("Failed to load dashboard data for %s", selected_account)
            st.error(
                "Dhan data could not be loaded. Check the selected profile's credentials "
                "and the broker service, then retry.",
                title="Data load failed",
            )

if st.session_state.get("dashboard_account") == selected_account:
    holdings = cast(list[Holding], st.session_state["dashboard_holdings"])
    ledger_entries = cast(list[LedgerEntry], st.session_state["dashboard_ledger"])
    period = cast(tuple[date, date], st.session_state["dashboard_period"])
    _render_holdings(holdings)
    st.divider()
    _render_ledger(ledger_entries, period)
