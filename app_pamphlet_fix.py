@app.route('/pamphlet/<int:plan_id>')
def pamphlet(plan_id):
    """パンフレット表示"""
    plan = Plan.query.get_or_404(plan_id)
    # plan_spotsをorder順にソート
    sorted_plan_spots = sorted(plan.plan_spots, key=lambda ps: ps.order)
    
    # SpotオブジェクトをJSON化可能な辞書に変換
    spots = [{
        'id': ps.spot.id,
        'name': ps.spot.name,
        'lat': ps.spot.lat,
        'lng': ps.spot.lng,
        'category': ps.spot.category,
        'description': ps.spot.description,
        'address': ps.spot.address
    } for ps in sorted_plan_spots]
    
    return render_template('pamphlet.html', plan=plan, spots=spots)
