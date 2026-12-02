from flask import (
    Flask,
    render_template,
    request,
    jsonify,
)
import json
import networkx as nx

from reduce import reduce_canonical
from weierstrass import weierstrass_locus

app = Flask(__name__)

@app.route("/")
def main():
    return render_template("index.html")

@app.route("/get-reduced-div", methods=["POST"])
def get_red_divisor():
    app_data = request.form
    # debugging
    print("app_data: ", app_data)
    edge_list = json.loads(app_data["adj"])
    base_v = json.loads(app_data["base_v"])
    G = nx.Graph(edge_list)
    
    red_divisor = reduce_canonical(G, base_v)
    # reduce_canonical sets a "voltage" attribute on each node of G, tracking
    # how many rounds it spent on fire while reducing the divisor towards
    # base_v. Net chip flow from u to v is voltage(v) - voltage(u); a positive
    # value means flow goes from u to v (as ordered in edge_list), negative
    # means v to u.
    edge_flow = [
        (u, v, G.nodes[v]["voltage"] - G.nodes[u]["voltage"])
        for (u, v) in edge_list
    ]
    return json.dumps({"divisor": red_divisor, "edges": edge_flow})
    
@app.route("/get-weierstrass-div", methods=["POST"])
def get_weierstrass_div():
    app_data = request.form
    # debugging
    print("app_data: ", app_data)
    edge_list = json.loads(app_data["adj"])
    G = nx.Graph(edge_list)

    w_divisor = weierstrass_locus(G)
    return json.dumps(w_divisor)

@app.route("/random-cubic", methods=["POST"])
def random_cubic():
    data = request.get_json()
    n = data.get("n")

    if not isinstance(n, int) or n < 4 or n % 2 != 0:
        return jsonify({"error": "n must be an even integer >= 4"}), 400

    try:
        G = nx.random_regular_graph(3, n)
    except nx.NetworkXError as e:
        return jsonify({"error": str(e)}), 400

    return jsonify({
        "nodes": list(G.nodes()),
        "edges": list(G.edges()),
    })