# app.pyに追加する内容

# プラン削除API（save_plan関数の後あたりに追加）
@app.route('/api/plans/<int:plan_id>', methods=['DELETE'])
def delete_plan(plan_id):
    """プラン削除"""
    plan = Plan.query.get_or_404(plan_id)
    
    # 権限チェック（ログインユーザーのプランのみ削除可能）
    user_id = session.get('user_id')
    if plan.user_id and plan.user_id != user_id:
        return jsonify({"error": "このプランを削除する権限がありません"}), 403
    
    try:
        db.session.delete(plan)
        db.session.commit()
        return jsonify({"message": "プランを削除しました"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500
