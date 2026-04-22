from flask import Blueprint, jsonify
from flask_login import login_required, current_user

from utils import build_analytics_data, build_weekly_insights, compute_focus_score, generate_recommendations


analytics_bp = Blueprint("analytics", __name__)


@analytics_bp.route("/analytics-data")
@login_required
def analytics_data():
    data = build_analytics_data(current_user.id)
    data["focus_score"] = compute_focus_score(current_user.id, data)
    data["recommendations"] = generate_recommendations(current_user.id)
    return jsonify(data)


@analytics_bp.route("/weekly-insights")
@login_required
def weekly_insights():
    return jsonify({"insights": build_weekly_insights(current_user.id)})
