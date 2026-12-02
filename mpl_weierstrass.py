"""
Displays a graph, where clicking on a vertex produces the reduced 
representative of the canonical divisor at that vertex.
"""

import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
from matplotlib.widgets import Button
import numpy as np
from reduce import *
from weierstrass import *
from utils import *

class ReducibleGraphWidget:
    """
    Attributes:
        self.G = networkx graph
        self.W = Weierstrass locus of G
        self.pos = position coordinates
    """
    def __init__(self, G, pos):
        self.G = G
        self.pos = pos
        self.genus = G.number_of_edges() - G.number_of_nodes() + 1
        self.W = None

        self.ax = None
        self.press = None

    def connect(self):
        """connect to all events necessary"""
        self.cidpress = self.ax.figure.canvas.mpl_connect(
            'pick_event', self.on_pick
        )
        self.cidwbutton = self.w_button.on_clicked(self.on_w_press)
        self.cidrbutton = self.r_button.on_clicked(self.on_r_press)

    def update_edge_arrows(self, G, options):
        """show/hide each edge's midpoint arrow, pointing the right way"""
        for e in G.edges():
            direction = options["edge_arrow_dir"][e]
            patch = self.drawn_edge_arrows[e]
            if direction == 0:
                patch.set_visible(False)
                continue
            p1, p2 = self.edge_arrow_endpoints[e]
            patch.set_positions(p1, p2) if direction > 0 else patch.set_positions(p2, p1)
            patch.set_visible(True)

    def draw(self):
        G, pos = self.G, self.pos
        fig, ax = plt.subplots()
        self.ax = ax
        ax.set_title('Click on vertex to reduce canonical divisor')

        # adjust the main plot to make room for the sliders
        fig.subplots_adjust(bottom=0.15)

        # Create a `matplotlib.widgets.Button` to reset
        ax_reset = fig.add_axes([0.6, 0.025, 0.3, 0.04])
        self.r_button = Button(
            ax_reset, 'Reduced divisor (reset)', hovercolor='0.975')
        ax_weier = fig.add_axes([0.15, 0.025, 0.25, 0.04])

        self.w_button = Button(
            ax_weier, 'Weierstrass locus', hovercolor='0.975')
        
        # transpose array 'pos' using zip
        xs, ys = zip(*[pos[v] for v in G.nodes()])
        # plot points with picker event option
        self.points, = ax.plot(
            # 10 points tolerance
            xs, ys, 'o', picker=True, pickradius=10 
        )
        options = self.make_start_options()
        self.drawn_edges = nx.draw_networkx_edges(
            G, pos, ax=self.ax, width=options["edge_width"])
        self.drawn_nodes = nx.draw_networkx_nodes(
            G, pos, ax=self.ax, node_color=options["node_color"])
        # drawn_labels is a dict whose values are ax.text() objects
        self.drawn_labels = nx.draw_networkx_labels(
            G, pos, ax=self.ax, labels=options["labels"])
        # drawn_edge_labels is a dict whose values are ax.text() objects.
        # Built by hand (rather than nx.draw_networkx_edge_labels) so each
        # label can sit offset perpendicular to its edge: that helper returns
        # CurvedArrowText objects whose draw() recomputes position from the
        # edge's arrow geometry every redraw, silently undoing set_position().
        self.drawn_edge_labels = {}
        for (u, w) in G.edges():
            p_u, p_w = np.array(pos[u]), np.array(pos[w])
            direction = p_w - p_u
            length = np.linalg.norm(direction)
            mid = (p_u + p_w) / 2
            if length > 0:
                unit = direction / length
                perp = np.array([-unit[1], unit[0]])
                label_xy = mid + perp * 0.3 * length
            else:
                label_xy = mid
            text = ax.text(
                label_xy[0], label_xy[1], options["edge_labels"][(u, w)],
                fontsize=8, horizontalalignment='center',
                verticalalignment='center',
            )
            self.drawn_edge_labels[(u, w)] = text

        # small FancyArrowPatch at each edge's midpoint, used to show flow
        # direction; hidden until a reduced divisor with nonzero flow is shown
        self.edge_arrow_endpoints = {}
        self.drawn_edge_arrows = {}
        for (u, w) in G.edges():
            p_u, p_w = np.array(pos[u]), np.array(pos[w])
            mid = (p_u + p_w) / 2
            offset = (p_w - p_u) * 0.1
            p1, p2 = mid - offset, mid + offset
            self.edge_arrow_endpoints[(u, w)] = (p1, p2)
            patch = FancyArrowPatch(
                p1, p2, arrowstyle='->', mutation_scale=12,
                color='darkkhaki', linewidth=1.5, shrinkA=0, shrinkB=0, zorder=2,
            )
            patch.set_visible(False)
            self.ax.add_patch(patch)
            self.drawn_edge_arrows[(u, w)] = patch
        self.update_edge_arrows(G, options)

    def make_start_options(self):
        G = self.G
        colors = []
        for v in G.nodes():
            colors.append("tab:blue" if G.degree[v] > 2 else "gray")
        labels = {}
        for v in G.nodes():
            labels[v] = (
                "" if G.degree[v] == 2 else str(G.degree[v] - 2)
            )
        options = {
            "node_color": colors,
            "labels": labels,
            "edge_labels": {e: "" for e in G.edges()},
            "edge_width": [1.0 for _ in G.edges()],
            "edge_arrow_dir": {e: 0 for e in G.edges()}
        }
        return options

    def make_reduce_options(self, q):
        G, g = self.G, self.genus
        red_K = reduce_canonical(G, q)
        # set node color options
        node_color = []
        for v in red_K:
            if v == q: 
                color = 'tab:red' if red_K[v] >= g else 'y'
                node_color.append(color)
            else:
                color = 'tab:blue' if red_K[v] > 0 else 'gray'
                node_color.append(color)
        positive_labels = {}
        for v in red_K:
            el = red_K[v]
            positive_labels[v] = el if el > 0 else ""
        edge_labels = {}
        edge_width = []
        edge_arrow_dir = {}
        for (u, w) in G.edges():
            # net chip flow from u to w is voltage(w) - voltage(u)
            flow = G.nodes[w]["voltage"] - G.nodes[u]["voltage"]
            edge_labels[(u, w)] = abs(flow) if flow != 0 else ""
            edge_width.append(5.0 if flow == 0 else 1.0)
            edge_arrow_dir[(u, w)] = 0 if flow == 0 else (1 if flow > 0 else -1)
        options = {
            "labels": positive_labels,
            "node_color": node_color,
            "edge_labels": edge_labels,
            "edge_width": edge_width,
            "edge_arrow_dir": edge_arrow_dir
        }
        return options

    def make_weierstrass_options(self):
        G, g, W = self.G, self.genus, self.W
        if W == None:
            print("W not stored, computing now")
            W = weierstrass_locus(G)
            self.W = W
        else: 
            print("W divisor stored")
        positive_labels = {}
        for v in G.nodes():
            el = (W[v] if W[v] > 0 else '')
            positive_labels[v] = el
        colors = []
        for v in G.nodes():
            color = 'tab:red' if W[v] > 0 else 'tab:gray'
            colors.append(color)
        options = {
            "labels": positive_labels,
            "node_color": colors,
            "edge_labels": {e: "" for e in G.edges()},
            "edge_width": [1.0 for _ in G.edges()],
            "edge_arrow_dir": {e: 0 for e in G.edges()}
        }
        return options

    def on_pick(self, event):
        print("picked vertex", *event.ind)
        G = self.G
        if event.artist != self.points:
            return
        n = len(event.ind)
        if not n:
            return
        for dataind in event.ind:
            v = list(G.nodes())[dataind]
            options = self.make_reduce_options(v)
            # update node colors to show support of reduce divisor
            self.drawn_nodes.set_color(options["node_color"])
            # update edge widths to highlight edges with zero flow
            self.drawn_edges.set_linewidth(options["edge_width"])
            # update edge arrows to show flow direction
            self.update_edge_arrows(G, options)
            # update labels to reflect reduced divisor coefficients
            for v in G.nodes():
                t = self.drawn_labels[v]
                label = options["labels"][v]
                t.set_text(label)
            for e in G.edges():
                t = self.drawn_edge_labels[e]
                label = options["edge_labels"][e]
                t.set_text(label)
        self.ax.figure.canvas.draw()

    def on_w_press(self, event):
        G = self.G
        options = self.make_weierstrass_options()
        # update node colors to show support of reduce divisor
        self.drawn_nodes.set_color(options["node_color"])
        # update edge widths to highlight edges with zero flow
        self.drawn_edges.set_linewidth(options["edge_width"])
        # update edge arrows to show flow direction
        self.update_edge_arrows(G, options)
        # update labels to reflect reduced divisor coefficients
        for v in G.nodes():
            t = self.drawn_labels[v]
            label = options["labels"][v]
            t.set_text(label)
        for e in G.edges():
            t = self.drawn_edge_labels[e]
            label = options["edge_labels"][e]
            t.set_text(label)
        self.ax.set_title('Weierstrass locus of canonical divisor')
        self.ax.figure.canvas.draw()

    def on_r_press(self, event):
        G = self.G
        options = self.make_start_options()
        # update node colors to show support of reduce divisor
        self.drawn_nodes.set_color(options["node_color"])
        # update edge widths to highlight edges with zero flow
        self.drawn_edges.set_linewidth(options["edge_width"])
        # update edge arrows to show flow direction
        self.update_edge_arrows(G, options)
        # update labels to reflect reduced divisor coefficients
        for v in G.nodes():
            t = self.drawn_labels[v]
            label = options["labels"][v]
            t.set_text(label)
        for e in G.edges():
            t = self.drawn_edge_labels[e]
            label = options["edge_labels"][e]
            t.set_text(label)
        self.ax.set_title('Click on vertex to reduce canonical divisor')
        self.ax.figure.canvas.draw()

if __name__ ==  "__main__":

    H = nx.frucht_graph()
    pos_H = nx.spring_layout(H, seed=52)
    G = subdivide(H, 7)
    # pos = nx.spring_layout(G, k=0.015, pos=pos_H, fixed=pos_H.keys())
    pos = nx.spring_layout(
        G, pos=pos_H, fixed=pos_H.keys(),
        k=0.018, 
        iterations=2000,
    )

    # H = nx.pappus_graph()
    # G = subdivide(H, 6)
    # pos = nx.spring_layout(G)

    # H = nx.heawood_graph()
    # G = subdivide(H, 6)
    # pos = nx.spring_layout(G)
    
    # H = nx.desargues_graph()
    # G = subdivide(H, 6)
    # pos = nx.spring_layout(G)

    # H = nx.tutte_graph()
    # G = subdivide(H, 6)
    # pos = nx.spring_layout(G)

    widget = ReducibleGraphWidget(G, pos)
    widget.draw()
    widget.connect()

    plt.show()